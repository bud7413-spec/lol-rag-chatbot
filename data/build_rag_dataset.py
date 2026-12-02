import glob
import json
import os
import re

BASE_DIR = "lol_knowledge_base"
OUTPUT_FILE = "rag_knowledge_dataset.json"


def parse_champion(filepath, text):
    filename = os.path.basename(filepath)
    clean_name = filename.replace("챔피언_", "").replace(".txt", "")

    # 첫 줄에서 제목, 역할군 추출
    title_match = re.search(r"챔피언명:\s*(.+)", text)
    title = title_match.group(1).strip() if title_match else clean_name

    alias_match = re.search(r"\(([^)]+)\)", title)
    alias = alias_match.group(1).strip() if alias_match else clean_name

    role_match = re.search(r"역할군:\s*(.+)", text)
    roles = [r.strip() for r in role_match.group(1).split(",")] if role_match else []

    return {
        "id": f"champion_{alias}",
        "category": "champion",
        "title": title,
        "content": text.strip(),
        "metadata": {
            "source": "CommunityDragon",
            "file_name": filename,
            "alias": alias,
            "roles": roles
        }
    }


def parse_item(filepath, text):
    filename = os.path.basename(filepath)
    # 예: 아이템_무한의 대검_3031.txt
    match = re.match(r"아이템_(.+)_(\d+)\.txt", filename)
    item_name = match.group(1) if match else filename
    item_id = match.group(2) if match else "0"

    price_match = re.search(r"총\s*(\d+)\s*골드", text)
    total_price = int(price_match.group(1)) if price_match else 0

    return {
        "id": f"item_{item_id}",
        "category": "item",
        "title": item_name,
        "content": text.strip(),
        "metadata": {
            "source": "CommunityDragon",
            "file_name": filename,
            "item_id": int(item_id),
            "total_price": total_price
        }
    }


def parse_rune(filepath, text):
    filename = os.path.basename(filepath)
    match = re.match(r"룬_(.+)_(\d+)\.txt", filename)
    rune_name = match.group(1) if match else filename
    rune_id = match.group(2) if match else "0"

    return {
        "id": f"rune_{rune_id}",
        "category": "rune",
        "title": rune_name,
        "content": text.strip(),
        "metadata": {
            "source": "CommunityDragon",
            "file_name": filename,
            "rune_id": int(rune_id)
        }
    }


def parse_metacritic(filepath, text):
    filename = os.path.basename(filepath)
    clean_name = filename.replace("메타크리틱_", "").replace(".txt", "")

    title_match = re.search(r"작품명:\s*(.+)", text)
    title = title_match.group(1).strip() if title_match else clean_name

    meta_match = re.search(r"메타스코어 \(전문가 평점\):\s*([^\s/]+)", text)
    metascore = meta_match.group(1).strip() if meta_match else None

    user_match = re.search(r"유저 스코어 \(사용자 평점\):\s*([^\s/]+)", text)
    user_score = user_match.group(1).strip() if user_match else None

    slug_id = re.sub(r"[^a-zA-Z0-9가-힣]", "_", title.lower()).strip("_")

    return {
        "id": f"metacritic_{slug_id}",
        "category": "metacritic",
        "title": title,
        "content": text.strip(),
        "metadata": {
            "source": "Metacritic",
            "file_name": filename,
            "metascore": metascore,
            "user_score": user_score
        }
    }


def main():
    dataset = []

    category_configs = [
        ("champions", parse_champion),
        ("items", parse_item),
        ("runes", parse_rune),
        ("metacritic", parse_metacritic),
    ]

    for folder, parser_func in category_configs:
        folder_path = os.path.join(BASE_DIR, folder, "*.txt")
        files = sorted(glob.glob(folder_path))
        for fp in files:
            with open(fp, "r", encoding="utf-8") as f:
                raw_text = f.read()
            if not raw_text.strip():
                continue
            record = parser_func(fp, raw_text)
            dataset.append(record)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as out_f:
        json.dump(dataset, out_f, ensure_ascii=False, indent=2)

    print(f"✅ 재가공 완료! 총 {len(dataset)}개 문서가 '{OUTPUT_FILE}'에 저장되었습니다.")

    # 카테고리별 통계 출력
    counts = {}
    for item in dataset:
        cat = item["category"]
        counts[cat] = counts.get(cat, 0) + 1
    for cat, cnt in counts.items():
        print(f"  - {cat}: {cnt}건")


if __name__ == "__main__":
    main()
