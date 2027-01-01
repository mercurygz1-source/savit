#!/usr/bin/env python3
"""
세이빗 무료 웹툴(1호기·2호기·영문 Etsy 수수료 계산기·영문 Etsy 가격 계산기) 방문자·클릭 카운터 조회 스크립트.

- 수집: Abacus (https://abacus.jasoncameron.dev) 무료 카운터 — 가입·키 불필요, CORS 지원
  namespace: mercurygz1-source.github.io
- 사이트 코드는 페이지뷰/계산 실행/클릭 순간마다
  https://abacus.jasoncameron.dev/hit/mercurygz1-source.github.io/<key> 를 1회 호출한다.
- 조회는 이 스크립트만 돌리면 된다(읽기 전용, 인증 없음):

    python3 scratch/savit-git/tools/savit_stats.py

  ※ 아직 한 번도 호출되지 않은 키는 404("Key not found") → 0으로 표시.
"""
import json
import sys
import time
import urllib.error
import urllib.request

NAMESPACE = "mercurygz1-source.github.io"
BASE = f"https://abacus.jasoncameron.dev/get/{NAMESPACE}/"
# Abacus는 짧은 간격의 연속 요청에 429(Too Many Requests)를 돌려준다.
# 키 사이에 간격을 두고, 429가 나면 잠시 쉬었다가 다시 조회한다.
REQUEST_DELAY = 0.8
RETRY_WAITS = (5, 10, 20)

COUNTERS = [
    ("1호기 · 계산기 (/)", [
        ("calc_view", "페이지뷰"),
        ("calc_run_tax", "연말정산 계산 실행 (세션당 1회)"),
        ("calc_run_elec", "전기세 계산 실행 (세션당 1회)"),
        ("calc_click_coupang", "쿠팡 링크 클릭"),
        ("calc_click_blog", "티스토리 내부글 클릭 (/9·/5·/4·링크 허브)"),
        ("calc_click_subsidy", "2호기 지원금 찾기 이동 클릭"),
        ("calc_click_kmong", "크몽 1호기(#952374) 클릭 (2순위 보조 섹션 — 놓친 공제·추가납부 경우)"),
        ("calc_click_kmong4", "크몽 4호기(#972233) 클릭 (2순위 보조 섹션 — 환급 알찬 경우 · 노션 가계부·구독·연말정산 19,000원)"),
        ("calc_share", "결과 공유하기 클릭"),
        ("calc_copy_summary", "결과 요약 복사 클릭"),
    ]),
    ("2호기 · 지원금 찾기 (/subsidy/)", [
        ("sub_view", "페이지뷰"),
        ("sub_run_match", "지원금 매칭 실행 (세션당 1회)"),
        ("sub_click_official", "결과 공식 링크 클릭 (신청처·정부24·복지로)"),
        ("sub_click_guide", "상세 가이드·링크 허브 클릭 (/9·/5·/8·/notice/3)"),
        ("sub_click_calc", "1호기 계산기 이동 클릭"),
        ("sub_click_kmong", "크몽 1호기(#952374) 클릭 (2순위 보조 섹션 — 직장인·청년·구직자)"),
        ("sub_click_kmong2", "크몽 2호기(#969974) 클릭 (2순위 보조 섹션 — 소상공인 · 무료 진단·샘플 문의)"),
        ("sub_click_coupang", "쿠팡 링크 클릭"),
        ("sub_share", "결과 공유하기 클릭"),
        ("sub_copy_summary", "결과 요약 복사 클릭"),
    ]),
    ("링크 허브(/notice/3) 경유 클릭", [
        ("notice3_to_calc1", "링크 허브 → 1호기 계산기 도착 (?ref=notice3)"),
        ("notice3_to_calc2", "링크 허브 → 2호기 지원금 찾기 도착 (?ref=notice3)"),
        ("notice3_to_kmong1", "링크 허브 → 크몽 1호기(#952374 · 연말정산 환급 계산기 10,000원)"),
        ("notice3_to_kmong2", "링크 허브 → 크몽 2호기(#969974 · 엑셀 매출관리 대시보드 39,000원부터)"),
        ("notice3_to_kmong3", "링크 허브 → 크몽 3호기(#970512 · 원페이지 랜딩페이지 99,000원부터)"),
        ("notice3_to_kmong4", "링크 허브 → 크몽 4호기(#972233 · 노션 가계부·연말정산 19,000원)"),
    ]),
    ("영문 Etsy 수수료 계산기 (/etsy-fee-calculator/)", [

        ("savit_etsy_calc_views", "페이지뷰"),
        ("savit_etsy_calc_run", "계산 실행 (세션당 1회)"),
        ("savit_etsy_calc_cta_gumroad", "Gumroad CTA 클릭 ($6.49 Launch)"),
        ("savit_etsy_calc_cta_etsy", "Etsy CTA 클릭 (50% Off)"),
        ("savit_etsy_calc_to_pricing", "가격 계산기(2호기)로 이동 클릭"),
        ("savit_etsy_calc_cta_allin1", "Gumroad 3-in-1 올인원 번들 CTA 클릭 ($11.99)"),
        ("savit_etsy_calc_res_allin1", "결과 아래 3-in-1 번들 pill 클릭 ($11.99)"),
        ("savit_etsy_calc_cta_bundle", "Gumroad 2-in-1 번들 CTA 클릭 ($8.99)"),
        ("savit_etsy_calc_freebie", "결과 카드 — 무료 세금 공제 치트시트 클릭 ($0+ · 실물 확대 컷)"),
        ("savit_etsy_calc_res_sheet", "결과 카드 — 2027 장부 시트 클릭 ($6.49 · 50% OFF · SAVIT20 링크)"),
        ("savit_etsy_calc_res_bundle", "결과 카드 — 2-in-1 번들 클릭 ($8.99)"),
        ("savit_etsy_calc_res_etsy2", "결과 카드 — Etsy 장부 시트(50% off) 클릭"),
        ("savit_etsy_calc_res_etsy1", "결과 카드 — Etsy 예산 플래너(33% off) 클릭"),
        ("savit_etsy_calc_res_etsy_shop", "결과 카드 — SavitStudio Etsy 샵 이동 클릭"),
        ("savit_etsy_calc_res_pricing", "결과 카드 — 가격 계산기로 이동 클릭"),
        ("savit_etsy_calc_to_pricing_banner", "하단 배너 — 가격 계산기(2호기)로 이동 클릭"),
        ("savit_etsy_calc_copy", "결과 요약 복사 클릭"),
        ("savit_etsy_calc_share", "결과 공유하기 클릭"),
        ("kdp1_fee", "KDP 1호기 책 카드 클릭 — Etsy Seller Profit & Tax Playbook ($7.99 · Kindle)"),
        ("kdp2_fee", "KDP 2호기 보조 링크 클릭 — 1099 Freelancer Tax Playbook ($7.99 · Kindle)"),
    ]),
    ("영문 Etsy 가격·마진 계산기 (/etsy-pricing-calculator/)", [
        ("savit_etsy_pricing_views", "페이지뷰"),
        ("savit_etsy_pricing_run", "계산 실행 (세션당 1회)"),
        ("savit_etsy_pricing_cta_bundle", "Gumroad 2-in-1 번들 CTA 클릭 ($8.99)"),
        ("savit_etsy_pricing_cta_etsy", "Etsy CTA 클릭 ($6.49 · 50% Off)"),
        ("savit_etsy_pricing_cta_gumroad", "Gumroad 2호기 링크 클릭 ($6.49)"),
        ("savit_etsy_pricing_copy", "가격 요약 복사 클릭"),
        ("savit_etsy_pricing_to_fee", "수수료 계산기(1호기)로 이동 클릭"),
        ("savit_etsy_pricing_cta_allin1", "Gumroad 3-in-1 올인원 번들 CTA 클릭 ($11.99)"),
        ("savit_etsy_pricing_res_allin1", "결과 아래 3-in-1 번들 pill 클릭 ($11.99)"),
        ("savit_etsy_pricing_freebie", "결과 카드 — 무료 세금 공제 치트시트 클릭 ($0+ · 실물 확대 컷)"),
        ("savit_etsy_pricing_res_sheet", "결과 카드 — 2027 장부 시트 클릭 ($6.49 · 50% OFF · SAVIT20 링크)"),
        ("savit_etsy_pricing_res_bundle", "결과 카드 — 2-in-1 번들 클릭 ($8.99)"),
        ("savit_etsy_pricing_res_etsy2", "결과 카드 — Etsy 장부 시트(50% off) 클릭"),
        ("savit_etsy_pricing_res_etsy1", "결과 카드 — Etsy 예산 플래너(33% off) 클릭"),
        ("savit_etsy_pricing_res_etsy_shop", "결과 카드 — SavitStudio Etsy 샵 이동 클릭"),
        ("savit_etsy_pricing_res_fee", "결과 카드 — 수수료 계산기(1호기)로 이동 클릭"),
        ("savit_etsy_pricing_to_fee_banner", "하단 배너 — 수수료 계산기(1호기)로 이동 클릭"),
        ("savit_etsy_pricing_share", "결과 공유하기 클릭"),
        ("kdp1_pricing", "KDP 1호기 책 카드 클릭 — Etsy Seller Profit & Tax Playbook ($7.99 · Kindle)"),
        ("kdp2_pricing", "KDP 2호기 보조 링크 클릭 — 1099 Freelancer Tax Playbook ($7.99 · Kindle)"),
    ]),
    ("영문 1099 세금·분기납부 계산기 (/1099-tax-calculator/)", [
        ("calc1099_views", "페이지뷰"),
        ("calc1099_runs", "계산 실행 (세션당 1회)"),
        ("kdp2_from_1099", "KDP 2호기 클릭 — 1099 Freelancer Tax Playbook ($7.99 · 주력 카드 + 하단 funnel)"),
        ("kdp1_from_1099", "KDP 1호기 보조 링크 클릭 — Etsy Seller Profit & Tax Playbook ($7.99)"),
        ("freebie_from_1099", "무료 세금 공제 치트시트 클릭 ($0+ · Gumroad fynnmu)"),
        ("calc1099_to_fee", "Etsy 수수료 계산기로 이동 클릭 (상단 nav · 결과 아래 · cross-banner)"),
        ("calc1099_to_pricing", "Etsy 가격 계산기로 이동 클릭 (상단 nav · 결과 아래)"),
        ("calc1099_cta_tracker", "Gumroad 1099 Tax Tracker 2027 클릭 ($14.99 · SAVIT20 20% off)"),
        ("calc1099_copy", "결과 요약 복사 클릭"),
        ("calc1099_share", "결과 공유하기 클릭"),
        ("calc1099_from_fee", "Etsy 수수료 계산기 → 1099 계산기 이동 클릭 (nav·footer)"),
        ("calc1099_from_pricing", "Etsy 가격 계산기 → 1099 계산기 이동 클릭 (nav·footer)"),
    ]),
    ("무광고 링크 허브 (/links/)", [
        ("links_view", "페이지뷰"),
        ("links_to_calc1", "1호기 연말정산·전기세 10초 계산기 클릭 (?ref=links)"),
        ("links_to_calc2", "2호기 내 지원금·월세환급 찾기 클릭 (?ref=links)"),
        ("links_to_post32", "글 /32 클릭 — 간소화에 안 뜨는 누락 6개"),
        ("links_to_post31", "글 /31 클릭 — 2027 내 돈 달력 12가지"),
        ("links_to_post30", "글 /30 클릭 — 새해 첫 월급 3,556,606원"),
        ("links_to_post29", "글 /29 클릭 — 꼬깔콘 1,800원 · 과자 8.9% 인상"),
        ("links_to_kmong1", "크몽 1호기(#952374 · 연말정산 환급 엑셀+체크리스트 10,000원부터)"),
        ("links_to_kmong2", "크몽 2호기(#969974 · 엑셀 매출관리 대시보드 39,000원부터)"),
        ("links_to_kmong3", "크몽 3호기(#970512 · 원페이지 랜딩페이지 99,000원부터)"),
        ("links_to_kmong4", "크몽 4호기(#972233 · 노션 가계부·구독·연말정산 19,000원부터)"),
        ("links_to_blog", "티스토리 블로그 클릭"),
        ("links_to_threads", "스레드 @savit.kr 클릭"),
        ("links_to_insta", "인스타그램 @savit.kr 클릭"),
    ]),
]


def get_value(key):
    """카운터 현재 값. 없으면 0, 통신 실패면 None. 429면 쉬었다가 재시도."""
    for attempt, wait in enumerate((0,) + RETRY_WAITS):
        if wait:
            time.sleep(wait)
        try:
            with urllib.request.urlopen(BASE + key, timeout=15) as r:
                data = json.load(r)
                return int(data.get("value", 0))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return 0
            if e.code == 429 and attempt < len(RETRY_WAITS):
                continue
            return None
        except Exception:
            return None
    return None


def main():
    as_json = "--json" in sys.argv
    result = {}
    first = True
    for section, items in COUNTERS:
        result[section] = []
        for key, label in items:
            if not first:
                time.sleep(REQUEST_DELAY)
            first = False
            result[section].append({"key": key, "label": label, "value": get_value(key)})

    if as_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return

    print("세이빗 웹툴 방문자·클릭 현황 (Abacus · mercurygz1-source.github.io)")
    print("=" * 62)
    for section, rows in result.items():
        print(f"\n[{section}]")
        for row in rows:
            val = row["value"]
            shown = "조회 실패" if val is None else f"{val:>6,}"
            print(f"  {shown}  {row['label']}")
            print(f"          key: {row['key']}")
    print("\n※ 계산 실행·매칭 실행은 입력할 때마다가 아니라 한 세션(방문)당 1회만 셉니다.")
    print("※ 페이지뷰는 페이지가 열릴 때마다 1회 셉니다.")


if __name__ == "__main__":
    main()
