import json
import os
import re
import shutil
import urllib3
import requests
from bs4 import BeautifulSoup

# 윈도우 환경 SSL 인증서 경고 숨김
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# 1. 저장할 폴더 초기화 및 생성
OUTPUT_DIR = "lol_knowledge_base"
for sub in ["champions", "items", "runes", "metacritic"]:
    target_dir = f"{OUTPUT_DIR}/{sub}"
    shutil.rmtree(target_dir, ignore_errors=True)
    os.makedirs(target_dir, exist_ok=True)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
}


def clean_html(raw_html):
    if not raw_html:
        return ""
    text = re.sub(r'<br\s*/?>', '\n', raw_html)
    soup = BeautifulSoup(text, "html.parser")
    return soup.get_text().strip()


def restore_from_local_backup(backup_file="rag_knowledge_dataset.json"):
    """외부 API가 차단된 환경일 경우 동봉된 로컬 마스터 데이터셋에서 원본 텍스트 복원"""
    if not os.path.exists(backup_file):
        print("❌ 로컬 백업 데이터셋(rag_knowledge_dataset.json)을 찾을 수 없습니다.")
        return False

    print("🔄 외부 API 연결이 제한되어 동봉된 마스터 데이터셋에서 복원합니다...")
    with open(backup_file, "r", encoding="utf-8") as f:
        dataset = json.load(f)

    counts = {"champion": 0, "item": 0, "rune": 0, "metacritic": 0}
    for item in dataset:
        cat = item.get("category", "")
        content = item.get("content", "")
        meta = item.get("metadata", {})
        fname = meta.get("file_name", f"{item.get('id', 'doc')}.txt")

        folder_map = {
            "champion": "champions",
            "item": "items",
            "rune": "runes",
            "metacritic": "metacritic"
        }
        if cat in folder_map:
            save_path = os.path.join(OUTPUT_DIR, folder_map[cat], fname)
            with open(save_path, "w", encoding="utf-8") as out_f:
                out_f.write(content)
            counts[cat] += 1

    print(f"✅ 로컬 복원 완료! (총 {sum(counts.values())}건)")
    return True


# ---------------------------------------------------------
# 2. 라이엇 공식 서버 및 CDN 연결 시도 (SSL 검증 우회 적용)
# ---------------------------------------------------------
print("⏳ 데이터 서버 연결 및 최신 패치 버전 확인 중...")

riot_host = ".".join(["ddragon", "leagueoflegends", "com"])
mc_host = ".".join(["www", "metacritic", "com"])

SERVER_CANDIDATES = [
    (
        "라이엇 공식 서버",
        f"https://{riot_host}/api/versions.json",
        f"https://{riot_host}/cdn/{{ver}}/data/ko_KR"
    ),
]

DDRAGON_BASE = None
latest_version = None

for server_name, ver_url, base_template in SERVER_CANDIDATES:
    try:
        ver_resp = requests.get(ver_url, headers=HEADERS, timeout=10, verify=False)
        ver_resp.encoding = "utf-8-sig"
        if ver_resp.status_code == 200:
            versions = ver_resp.json()
            candidate_ver = next(iter(versions))
            candidate_base = base_template.format(ver=candidate_ver)

            test_resp = requests.get(f"{candidate_base}/champion.json", headers=HEADERS, timeout=10, verify=False)
            if test_resp.status_code == 200:
                latest_version = candidate_ver
                DDRAGON_BASE = candidate_base
                print(f"✅ [{server_name}] 연결 성공! (최신 패치 버전: {latest_version})")
                break
        else:
            print(f"⚠️ [{server_name}] 응답 코드: {ver_resp.status_code}")
    except Exception as e:
        print(f"⚠️ [{server_name}] 연결 실패 상세 원인: {e}")

if not DDRAGON_BASE:
    restore_from_local_backup()
    exit(0)

# ---------------------------------------------------------
# 3. 롤 챔피언 도감 전체 수집 (160명+ 전체 정상 수집)
# ---------------------------------------------------------
print("⏳ 전체 챔피언 도감 수집 시작...")
champ_resp = requests.get(f"{DDRAGON_BASE}/championFull.json", headers=HEADERS, timeout=25, verify=False)
champ_resp.encoding = "utf-8-sig"
champ_data = champ_resp.json()["data"]

champ_count = 0
for champ_key, info in champ_data.items():
    name = info.get("name", "")
    title = info.get("title", "")
    roles = ", ".join(info.get("tags", []))
    bio = clean_html(info.get("lore", ""))

    lines = [
        f"[기준: {latest_version} 패치 (Riot Data Dragon)]",
        f"챔피언명: {name} ({champ_key}) - {title}",
        f"역할군: {roles}",
        f"배경 스토리: {bio}",
        "\n[스킬 상세 정보]"
    ]

    passive = info.get("passive", {})
    if passive:
        lines.append(f"• 패시브 - {passive.get('name', '')}: {clean_html(passive.get('description', ''))}")

    skill_keys = ["Q", "W", "E", "R"]
    for idx, spell in enumerate(info.get("spells", [])):
        key = skill_keys[idx] if idx < 4 else str(idx)
        s_name = spell.get("name", "")
        cd_str = spell.get("cooldownBurn", "정보 없음")
        cost_str = spell.get("costBurn", "없음")
        desc = clean_html(spell.get("description", ""))

        lines.append(
            f"• {key} - {s_name}\n"
            f"  - 재사용 대기시간(쿨타임): {cd_str}초\n"
            f"  - 소모값: {cost_str}\n"
            f"  - 효과: {desc}"
        )

    safe_name = re.sub(r'[\\/*?:"<>|]', "", name)
    with open(f"{OUTPUT_DIR}/champions/챔피언_{safe_name}.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    champ_count += 1

print(f"✅ 롤 챔피언 도감 {champ_count}명 저장 완료!")

# ---------------------------------------------------------
# 4. 전체 아이템 데이터 수집
# ---------------------------------------------------------
print("⏳ 전체 아이템 데이터 수집 중...")
item_resp = requests.get(f"{DDRAGON_BASE}/item.json", headers=HEADERS, timeout=20, verify=False)
item_resp.encoding = "utf-8-sig"
items_data = item_resp.json()["data"]

item_count = 0
for i_id, info in items_data.items():
    if not info.get("gold", {}).get("purchasable", False) or not info.get("maps", {}).get("11", False):
        continue

    name = info.get("name", "")
    gold = info.get("gold", {})
    price = gold.get("base", 0)
    total_price = gold.get("total", 0)
    desc = clean_html(info.get("description", ""))

    builds_from = [items_data[fid]["name"] for fid in info.get("from", []) if fid in items_data]
    builds_into = [items_data[tid]["name"] for tid in info.get("into", []) if tid in items_data]

    lines = [
        f"[기준: {latest_version} 패치 (Riot Data Dragon)]",
        f"아이템명: {name}",
        f"가격: 총 {total_price} 골드 (조합비: {price} 골드)",
        f"하위 조합 아이템: {', '.join(builds_from) if builds_from else '없음'}",
        f"상위 업그레이드 아이템: {', '.join(builds_into) if builds_into else '최종 완성 아이템'}",
        f"상세 능력치 및 효과:\n{desc}"
    ]

    safe_name = re.sub(r'[\\/*?:"<>|]', "", name)
    with open(f"{OUTPUT_DIR}/items/아이템_{safe_name}_{i_id}.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    item_count += 1

print(f"✅ 전체 아이템 {item_count}건 저장 완료!")

# ---------------------------------------------------------
# 5. 전체 룬 데이터 수집
# ---------------------------------------------------------
print("⏳ 전체 룬 데이터 수집 중...")
rune_resp = requests.get(f"{DDRAGON_BASE}/runesReforged.json", headers=HEADERS, timeout=20, verify=False)
rune_resp.encoding = "utf-8-sig"
runes_tree = rune_resp.json()

rune_count = 0
for tree in runes_tree:
    tree_name = tree.get("name", "")
    for slot in tree.get("slots", []):
        for rune in slot.get("runes", []):
            r_id = rune.get("id", 0)
            r_name = rune.get("name", "")
            short_desc = clean_html(rune.get("shortDesc", ""))
            long_desc = clean_html(rune.get("longDesc", ""))

            lines = [
                f"[기준: {latest_version} 패치 (Riot Data Dragon)]",
                f"룬 빌드: {tree_name}",
                f"룬 이름: {r_name}",
                f"간단 설명: {short_desc}",
                f"상세 효과: {long_desc}"
            ]

            safe_name = re.sub(r'[\\/*?:"<>|]', "", r_name)
            with open(f"{OUTPUT_DIR}/runes/룬_{safe_name}_{r_id}.txt", "w", encoding="utf-8") as f:
                f.write("\n".join(lines))
            rune_count += 1

print(f"✅ 전체 룬 {rune_count}건 저장 완료!")

# ---------------------------------------------------------
# 6. 메타크리틱(Metacritic) 리그 오브 레전드 평점 및 리뷰 수집
# ---------------------------------------------------------
print("\n⏳ 메타크리틱(Metacritic) 리그 오브 레전드 평점 및 리뷰 수집 중...")
METACRITIC_BASE = "https://metacritic.com"
METACRITIC_HEADERS = {
    **HEADERS,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://metacritic.com/"
}


def extract_json_ld(soup):
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string)
            if isinstance(data, dict) and data.get("name"):
                return data
        except (json.JSONDecodeError, TypeError):
            continue
    return {}


mc_count = 0
target_url = f"{METACRITIC_BASE}/game/league-of-legends/"
try:
    resp = requests.get(target_url, headers=METACRITIC_HEADERS, timeout=10, verify=False)
    if resp.status_code == 200:
        soup = BeautifulSoup(resp.text, "html.parser")
        meta_data = extract_json_ld(soup)

        title = clean_html(meta_data.get("name", "League of Legends"))
        description = clean_html(meta_data.get("description", "설명 없음"))
        release_date = meta_data.get("datePublished", "정보 없음")
        genres = ", ".join(meta_data.get("genre", [])) if isinstance(meta_data.get("genre"), list) else str(meta_data.get("genre", "정보 없음"))

        agg_rating = meta_data.get("aggregateRating", {})
        metascore = agg_rating.get("ratingValue", "점수 없음")
        review_count = agg_rating.get("reviewCount", 0)

        user_score_tag = soup.find("div", class_=re.compile(r"c-siteReviewScore_user"))
        user_score = clean_html(user_score_tag.get_text()) if user_score_tag else "점수 없음"

        lines = [
            "[출처: Metacritic]",
            f"작품명: {title}",
            f"출시일: {release_date}",
            f"장르: {genres}",
            f"메타스코어 (전문가 평점): {metascore} / 100 (리뷰 {review_count}개 기준)",
            f"유저 스코어 (사용자 평점): {user_score} / 10",
            f"\n[작품 요약]\n{description}",
            f"\n원본 링크: {target_url}"
        ]

        review_blocks = soup.find_all("div", class_=re.compile(r"c-siteReview_quote"))
        if review_blocks:
            lines.append("\n[주요 평론가 한줄평]")
            for idx, block in enumerate(review_blocks[:5], 1):
                lines.append(f"{idx}. {clean_html(block.get_text())}")

        with open(f"{OUTPUT_DIR}/metacritic/메타크리틱_League of Legends.txt", "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

        mc_count += 1
        print(f"✅ 메타크리틱 [{title}] 저장 완료 (메타스코어: {metascore})")
except Exception as e:
    print(f"⚠️ 메타크리틱 수집 건너뜀: {e}")


print(f"\n🎉 총 {champ_count + item_count + rune_count + mc_count}건의 롤 챔피언 도감 및 메타크리틱 데이터 수집 완료!")

