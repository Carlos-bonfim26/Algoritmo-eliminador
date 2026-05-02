"""
filter_expired.py
-----------------
Lê um arquivo JSON e retorna apenas os itens com datas VENCIDAS (passado).

Regras:
  - scheduleType == "ONCE"  → verifica onceRecurrence.endTime (formato ISO datetime)
  - scheduleType != "ONCE"  → verifica <tipo>Recurrence.recurrenceRange.scheduleEndDate (formato YYYY-MM-DD)

Uso:
  python filter_expired.py <arquivo.json>
  python filter_expired.py <arquivo.json> --output resultado.json
"""

import json
import sys
import argparse
from datetime import datetime, timezone, date


def find_recurrence_range(schedule: dict) -> dict | None:
    """Procura recurrenceRange dentro de qualquer chave *Recurrence do schedule."""
    for key, value in schedule.items():
        if isinstance(value, dict) and "recurrenceRange" in value:
            return value["recurrenceRange"]
    return None


def is_expired(item: dict) -> bool:
    """Retorna True se o item está com data vencida (no passado)."""
    try:
        schedule = item["value"]["schedule"]
        schedule_type = schedule.get("scheduleType", "")

        if schedule_type == "ONCE":
            end_time_str = schedule["onceRecurrence"]["endTime"]
            # Formato: "2026-04-16T21:50:05" — sem timezone, tratar como local
            end_dt = datetime.fromisoformat(end_time_str)
            now = datetime.now()
            return end_dt < now

        else:
            recurrence_range = find_recurrence_range(schedule)
            if recurrence_range is None:
                print(f"  [AVISO] Item '{item.get('objectId')}' sem recurrenceRange — ignorado.")
                return False

            end_date_str = recurrence_range["scheduleEndDate"]
            end_date = date.fromisoformat(end_date_str)  # "2034-04-03"
            today = date.today()
            return end_date < today

    except (KeyError, ValueError) as e:
        print(f"  [ERRO] Problema ao processar item '{item.get('objectId')}': {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description="Filtra itens com datas vencidas de um JSON.")
    parser.add_argument("arquivo", help="Caminho para o arquivo JSON de entrada")
    parser.add_argument("--output", "-o", help="Salvar resultado em arquivo JSON (opcional)")
    args = parser.parse_args()

    # Leitura do JSON
    try:
        with open(args.arquivo, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        print(f"Erro: Arquivo '{args.arquivo}' não encontrado.")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"Erro: JSON inválido — {e}")
        sys.exit(1)

    items = data.get("items", [])
    print(f"\nTotal de itens encontrados: {len(items)}")
    print(f"Data/hora atual: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

    expired = [item for item in items if is_expired(item)]

    print(f"{'='*60}")
    print(f"Itens com datas VENCIDAS: {len(expired)}")
    print(f"{'='*60}\n")

    for item in expired:
        name = item["value"]["generalProperties"].get("name", "sem nome")
        schedule = item["value"]["schedule"]
        stype = schedule.get("scheduleType")

        if stype == "ONCE":
            end = schedule["onceRecurrence"]["endTime"]
            info = f"endTime: {end}"
        else:
            rr = find_recurrence_range(schedule)
            end = rr["scheduleEndDate"] if rr else "N/A"
            info = f"scheduleEndDate: {end}"

        print(f"  • [{stype}] {name}")
        print(f"    objectId : {item['objectId']}")
        print(f"    {info}\n")

    # Saída em JSON
    result = {"total_expired": len(expired), "items": expired}

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"Resultado salvo em: {args.output}")
    else:
        print("--- JSON de saída ---")
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()