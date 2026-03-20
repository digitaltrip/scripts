#!/usr/bin/env python3
"""
Script para listar todos os canais cadastrados na plataforma NICE inContact (CXone).

Autenticação via Access Key (recomendado para aplicações backend).
Documentação: https://developer.niceincontact.com/API/AdminAPI
"""

import os
import sys
import json
import requests


# ---------------------------------------------------------------------------
# Configuração — preencha as variáveis de ambiente ou edite diretamente
# ---------------------------------------------------------------------------
ACCESS_KEY_ID     = os.getenv("NICEINCONTACT_ACCESS_KEY_ID", "")
ACCESS_KEY_SECRET = os.getenv("NICEINCONTACT_ACCESS_KEY_SECRET", "")

# URL base de autenticação (padrão North America; ajuste para sua região)
AUTH_BASE_URL = os.getenv(
    "NICEINCONTACT_AUTH_URL",
    "https://cxone.niceincontact.com/auth/token"
)

# Versão da API (altere se necessário)
API_VERSION = os.getenv("NICEINCONTACT_API_VERSION", "v28.0")
# ---------------------------------------------------------------------------


def get_access_token(auth_url: str, access_key_id: str, access_key_secret: str) -> dict:
    """
    Obtém o access token usando Access Key (fluxo client_credentials).
    Retorna o dicionário completo com access_token, api_endpoint, etc.
    """
    payload = {
        "grant_type": "client_credentials",
        "client_id": access_key_id,
        "client_secret": access_key_secret,
    }
    headers = {"Content-Type": "application/x-www-form-urlencoded"}

    response = requests.post(auth_url, data=payload, headers=headers, timeout=30)

    if response.status_code != 200:
        print(f"[ERRO] Falha na autenticação: {response.status_code}")
        print(response.text)
        sys.exit(1)

    return response.json()


def discover_api_base_url(token_data: dict) -> str:
    """
    Extrai a base URL da API a partir do token de autenticação.
    O campo 'api_endpoint' ou 'resource_server_base_uri' contém o host correto.
    """
    for field in ("api_endpoint", "resource_server_base_uri", "sub"):
        if field in token_data:
            value = token_data[field]
            # Normaliza para garantir https://
            if not value.startswith("http"):
                value = f"https://{value}"
            return value.rstrip("/")

    # Fallback — padrão North America
    return "https://api-na1.niceincontact.com"


def list_channels(api_base_url: str, access_token: str, api_version: str) -> list:
    """
    Chama o endpoint GET /channels e retorna a lista de canais.
    """
    url = f"{api_base_url}/inContactAPI/services/{api_version}/channels"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Accept": "application/json",
    }

    response = requests.get(url, headers=headers, timeout=30)

    if response.status_code == 401:
        print("[ERRO] Token inválido ou expirado (401 Unauthorized).")
        sys.exit(1)
    elif response.status_code == 403:
        print("[ERRO] Sem permissão para acessar este recurso (403 Forbidden).")
        sys.exit(1)
    elif response.status_code != 200:
        print(f"[ERRO] Falha ao listar canais: {response.status_code}")
        print(response.text)
        sys.exit(1)

    data = response.json()

    # O response pode envolver os itens em campos como 'channels', 'resultSet', etc.
    for key in ("channels", "resultSet", "items", "data"):
        if key in data:
            return data[key]

    # Se não houver wrapper, tenta retornar a lista diretamente
    if isinstance(data, list):
        return data

    return [data]


def print_channels(channels: list) -> None:
    """Exibe os canais de forma legível no terminal."""
    if not channels:
        print("Nenhum canal encontrado.")
        return

    print(f"\n{'='*60}")
    print(f"  CANAIS CADASTRADOS ({len(channels)} encontrado(s))")
    print(f"{'='*60}")

    for i, channel in enumerate(channels, start=1):
        print(f"\n[{i}] Canal")
        print(f"    ID          : {channel.get('channelId', channel.get('id', 'N/A'))}")
        print(f"    Nome        : {channel.get('channelName', channel.get('name', 'N/A'))}")
        print(f"    Tipo        : {channel.get('channelType', channel.get('type', 'N/A'))}")
        print(f"    Status      : {channel.get('isActive', channel.get('status', 'N/A'))}")

        # Exibe campos extras relevantes quando existirem
        for extra_key in ("description", "mediaType", "skillId", "outboundCallerIdName"):
            if extra_key in channel:
                label = extra_key[0].upper() + extra_key[1:]
                print(f"    {label:<12}: {channel[extra_key]}")

    print(f"\n{'='*60}\n")


def main():
    # Valida credenciais
    if not ACCESS_KEY_ID or not ACCESS_KEY_SECRET:
        print(
            "[ERRO] Credenciais não configuradas.\n"
            "Defina as variáveis de ambiente:\n"
            "  NICEINCONTACT_ACCESS_KEY_ID\n"
            "  NICEINCONTACT_ACCESS_KEY_SECRET\n"
            "\nOu edite as variáveis no topo deste script."
        )
        sys.exit(1)

    print("[1/3] Autenticando na plataforma NICE inContact...")
    token_data = get_access_token(AUTH_BASE_URL, ACCESS_KEY_ID, ACCESS_KEY_SECRET)
    access_token = token_data["access_token"]
    print("      Autenticação bem-sucedida.")

    print("[2/3] Descobrindo base URL da API...")
    api_base_url = discover_api_base_url(token_data)
    print(f"      Base URL: {api_base_url}")

    print(f"[3/3] Listando canais (API {API_VERSION})...")
    channels = list_channels(api_base_url, access_token, API_VERSION)

    print_channels(channels)

    # Salva resultado em JSON para uso posterior
    output_file = "channels_output.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(channels, f, indent=2, ensure_ascii=False)
    print(f"Resultado salvo em: {output_file}\n")


if __name__ == "__main__":
    main()
