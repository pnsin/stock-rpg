"""AI 주식 장부 (Streamlit)

AI가 장기 우상향 종목(미국 주식·ETF)을 골라 매달 가상으로 사서 보유하고, S&P500을 그냥 들고 있는 것보다
나았는지를 날짜별 표로 보여 주어 AI에 대한 신뢰를 쌓는 장부. 화면은 탭 3개: 매매 장부 / 성적 / 시장 지도.

실행:  streamlit run app.py
"""
import json
import urllib.parse
import xml.etree.ElementTree as ET

import altair as alt
import numpy as np
import pandas as pd
import requests
import streamlit as st

st.set_page_config(page_title="AI 주식 장부", page_icon="📊", layout="centered")

# ------------------------------------------------------------------ 색
T = {
    "paper": "#FAF9F5", "card": "#FFFFFF", "sub": "#F2EFE9", "line": "#DCD8CE",
    "ink": "#191918", "ink2": "#55514A", "ink3": "#736F66",
    "accent": "#D97757", "accent_d": "#C26344", "accent_l": "#FDF2EE",
    "sage": "#4A6B5D", "sage_l": "#EBF2EE", "gold": "#D4A359", "red": "#C84B31",
}

st.markdown(
    f"""
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@24,500,1,0" />
<style>
.block-container {{ padding-top: 4.2rem; max-width: 760px; }}
html, body, [class*="css"] {{ font-variant-numeric: tabular-nums; }}
.ph {{ display:flex; align-items:center; gap:14px; padding-bottom:12px; margin-bottom:6px;
      border-bottom:1px solid {T['line']}; position:relative; }}
.ph::after {{ content:""; position:absolute; left:0; bottom:-1px; width:120px; height:3px;
      background:{T['accent']}; border-radius:3px; }}
.ph-ic {{ width:52px; height:52px; border-radius:16px; display:flex; align-items:center; justify-content:center;
      background:linear-gradient(135deg, #E8906F, {T['accent_d']}); color:#fff; }}
.ph-ic span {{ font-size:30px; }}
.ph-pill {{ display:inline-block; font-size:.72rem; font-weight:700; color:{T['accent_d']};
      background:{T['accent_l']}; border-radius:999px; padding:2px 10px; }}
.ph-t {{ font-size:1.65rem; font-weight:800; color:{T['ink']}; line-height:1.2; }}
.ms {{ font-family:'Material Symbols Rounded'; font-weight:normal; font-style:normal; line-height:1;
      letter-spacing:normal; text-transform:none; display:inline-block; white-space:nowrap;
      -webkit-font-feature-settings:'liga'; vertical-align:-4px; }}
.cardx {{ background:{T['card']}; border:1px solid {T['line']}; border-radius:14px; padding:16px 18px;
      box-shadow:0 2px 10px rgba(25,25,24,.04); margin-bottom:10px; }}
.big {{ text-align:center; }}
.big .lab {{ font-size:.85rem; color:{T['ink3']}; font-weight:600; }}
.big .num {{ font-size:2.1rem; font-weight:800; line-height:1.15; }}
.big .sub {{ font-size:.8rem; color:{T['ink2']}; }}
.tip {{ display:flex; gap:10px; align-items:flex-start; padding:7px 0; color:{T['ink']}; font-size:.95rem; }}
.tip .ms {{ font-size:20px; color:{T['accent']}; }}
.res {{ display:flex; align-items:center; justify-content:space-between; gap:8px; }}
.res .who {{ font-weight:700; color:{T['ink']}; }}
.res .meta {{ font-size:.8rem; color:{T['ink3']}; }}
.chip {{ display:inline-block; border-radius:999px; padding:3px 12px; font-weight:700; font-size:.85rem; }}
.ok {{ background:{T['sage_l']}; color:{T['sage']}; }}
.no {{ background:{T['accent_l']}; color:{T['accent_d']}; }}
.wait {{ background:{T['sub']}; color:{T['ink2']}; }}
.duo {{ display:grid; grid-template-columns:1fr 1fr; gap:10px; }}
.trio {{ display:grid; grid-template-columns:1fr 1fr 1fr; gap:8px; }}
.duo .cardx, .trio .cardx {{ margin-bottom:0; padding:14px 8px; }}
.meta2 {{ font-size:.8rem; color:{T['ink3']}; margin-bottom:8px; }}
div[data-testid="stExpander"] details {{ background:{T['card']}; border:1px solid {T['line']}; border-radius:14px;
      box-shadow:0 2px 10px rgba(25,25,24,.04); }}
div[data-testid="stExpander"] summary p {{ font-size:.98rem; }}
.st-key-pickrow {{ gap:10px; }}
.tbl {{ overflow-x:auto; border:1px solid #E0DCD3; border-radius:12px; background:#fff; }}
.tbl table {{ border-collapse:collapse; font-size:12.5px; min-width:100%; }}
.tbl thead td, .tbl thead th {{ background:{T['sub']}; font-weight:700; color:{T['ink2']}; text-align:center; padding:6px 4px; font-size:11.5px; white-space:nowrap; }}
.tbl th {{ text-align:left; padding:5px 6px; border-bottom:1px solid #EEEAE2; min-width:84px; background:#fff; white-space:nowrap; position:sticky; left:0; z-index:1; }}
.tbl thead th {{ background:{T['sub']}; }}
.tbl th b {{ display:block; font-size:12.5px; }}
.tbl th span {{ font-size:10px; color:{T['ink3']}; font-weight:500; }}
.tbl td {{ text-align:center; border-bottom:1px solid #EEEAE2; border-left:1px solid #F2EFE9; padding:0 4px; height:38px; min-width:38px; font-weight:700; font-size:11.5px; white-space:nowrap; }}
.tbl td.pos {{ background:#E3F1E6; color:#1E6B34; }}
.tbl td.neg {{ background:#FBE4DF; color:#A3321F; }}
.tbl td.live {{ background:#fff; box-shadow:inset 0 0 0 1.5px {T['line']}; }}
.tbl table.plain td {{ font-weight:600; font-size:11.5px; height:32px; }}
.tag {{ font-size:11px; background:{T['sub']}; border-radius:99px; padding:1px 8px; color:{T['ink2']}; font-weight:700; }}
.cardx h4 {{ margin:0 0 6px; font-size:1rem; color:{T['ink']}; }}
.res {{ padding:5px 0; border-bottom:1px solid #F2EFE9; }}
.lab2 {{ font-weight:800; color:#191918; margin:4px 0 8px; text-align:center; }}
.note {{ font-size:.82rem; color:{T['ink3']}; text-align:center; margin-top:4px; }}
.why b {{ color:{T['ink']}; }}
.why {{ color:{T['ink2']}; font-size:.93rem; line-height:1.65; }}
.why a {{ color:{T['accent_d']}; text-decoration:none; }}
div[data-testid="stTabs"] button p {{ font-weight:700; font-size:1rem; }}
.st-key-up button, .st-key-down button {{ height:52px; font-size:1.05rem; font-weight:800; border-radius:12px; }}
.st-key-up button {{ background:{T['sage_l']}; color:{T['sage']}; border:none; }}
.st-key-down button {{ background:{T['accent_l']}; color:{T['accent_d']}; border:none; }}
@media (max-width:640px) {{
  .block-container {{ padding-left:.9rem; padding-right:.9rem; padding-top:3.9rem; }}
  div[data-testid="stTabs"] [role=tablist] {{ gap:.9rem; }}
  div[data-testid="stTabs"] button p {{ font-size:.92rem; }}
  .ph-t {{ font-size:1.35rem; }}
  .big .num {{ font-size:1.5rem; }}
  .trio .big .num {{ font-size:1.3rem; }}
  .big .sub {{ font-size:.72rem; }}
}}
</style>
""",
    unsafe_allow_html=True,
)


def ms(name: str) -> str:
    return f"<span class='ms'>{name}</span>"


def page_header(title: str, group: str, icon: str):
    st.markdown(
        f"<div class='ph'><div class='ph-ic'>{ms(icon)}</div>"
        f"<div><span class='ph-pill'>{group}</span><div class='ph-t'>{title}</div></div></div>",
        unsafe_allow_html=True,
    )


# ------------------------------------------------------------------ 비밀번호
def check_password() -> bool:
    if st.session_state.get("auth_ok"):
        return True
    try:
        pw = st.secrets["APP_PASSWORD"]
    except Exception:  # noqa: BLE001
        pw = None
    page_header("AI 주식 장부", "로그인", "lock")
    if not pw:
        st.error("비밀번호가 설정되지 않았어요. 앱 Settings → Secrets에 APP_PASSWORD를 넣어 주세요.")
        return False
    with st.form("login"):
        typed = st.text_input("비밀번호", type="password", label_visibility="collapsed", placeholder="비밀번호")
        if st.form_submit_button("들어가기", type="primary", width="stretch"):
            if typed == pw:
                st.session_state["auth_ok"] = True
                st.rerun()
            st.error("비밀번호가 맞지 않아요.")
    return False


if not check_password():
    st.stop()

# ------------------------------------------------------------------ 대상 종목
# (티커, 이름, 한 줄 소개, 섹터, 대략 시가총액·운용자산 $B — 실시간 값을 못 받을 때만 씀)
STOCKS = [
    ("AAPL", "애플", "아이폰·맥", "기술", 3900), ("MSFT", "마이크로소프트", "윈도우·클라우드", "기술", 3700),
    ("NVDA", "엔비디아", "AI용 칩", "기술", 4500), ("AVGO", "브로드컴", "통신·AI 칩", "기술", 1600),
    ("ORCL", "오라클", "데이터베이스·클라우드", "기술", 600), ("AMD", "AMD", "컴퓨터·서버용 칩", "기술", 350),
    ("CRM", "세일즈포스", "기업용 소프트웨어", "기술", 250), ("CSCO", "시스코", "네트워크 장비", "기술", 270),
    ("PLTR", "팔란티어", "데이터 분석 소프트웨어", "기술", 400), ("IBM", "IBM", "기업용 IT", "기술", 260),
    ("GOOGL", "알파벳(구글)", "검색·유튜브", "커뮤니케이션", 3500), ("META", "메타", "페이스북·인스타그램", "커뮤니케이션", 1700),
    ("NFLX", "넷플릭스", "영상 스트리밍", "커뮤니케이션", 450), ("DIS", "디즈니", "영화·테마파크", "커뮤니케이션", 200),
    ("AMZN", "아마존", "온라인 쇼핑·클라우드", "소비", 2400), ("TSLA", "테슬라", "전기차", "소비", 1400),
    ("WMT", "월마트", "대형 할인마트", "소비", 850), ("COST", "코스트코", "창고형 마트", "소비", 400),
    ("HD", "홈디포", "집수리 용품점", "소비", 380), ("MCD", "맥도날드", "햄버거", "소비", 220),
    ("KO", "코카콜라", "음료", "소비", 300), ("PEP", "펩시코", "음료·과자", "소비", 200),
    ("PG", "P&G", "생활용품", "소비", 350), ("PM", "필립모리스", "담배", "소비", 240),
    ("BRK-B", "버크셔 해서웨이", "워런 버핏의 지주회사", "금융", 1050), ("JPM", "JP모건", "미국 최대 은행", "금융", 850),
    ("V", "비자", "카드 결제망", "금융", 680), ("MA", "마스터카드", "카드 결제망", "금융", 520),
    ("BAC", "뱅크오브아메리카", "대형 은행", "금융", 380), ("WFC", "웰스파고", "대형 은행", "금융", 270),
    ("GS", "골드만삭스", "투자은행", "금융", 260),
    ("LLY", "일라이 릴리", "비만·당뇨 치료제", "헬스케어", 950), ("UNH", "유나이티드헬스", "건강보험", "헬스케어", 300),
    ("JNJ", "존슨앤드존슨", "의약품·의료기기", "헬스케어", 480), ("ABBV", "애브비", "면역질환 치료제", "헬스케어", 400),
    ("MRK", "머크", "의약품·백신", "헬스케어", 250),
    ("XOM", "엑슨모빌", "석유·가스", "에너지·산업", 480), ("CVX", "셰브론", "석유·가스", "에너지·산업", 300),
    ("GE", "GE 에어로스페이스", "항공기 엔진", "에너지·산업", 320), ("CAT", "캐터필러", "건설 장비", "에너지·산업", 250),
]
ETFS = [
    ("SPY", "S&P500", "미국 대형주 500개", "ETF", 680), ("QQQ", "나스닥100", "기술주 중심 100개", "ETF", 400),
    ("DIA", "다우30", "미국 대표 30개", "ETF", 40), ("IWM", "러셀2000", "미국 중소형주", "ETF", 70),
    ("SOXX", "반도체", "반도체 기업 묶음", "ETF", 15), ("SCHD", "배당", "배당 성장주 묶음", "ETF", 70),
    ("XLF", "금융 섹터", "은행·카드·보험", "ETF", 50), ("XLE", "에너지 섹터", "석유·가스", "ETF", 30),
    ("TLT", "미국 장기채", "20년 이상 국채", "ETF", 50), ("GLD", "금", "금 현물", "ETF", 110),
]
INFO = {t: {"name": n, "intro": i, "sector": sc, "cap": c, "etf": sc == "ETF"} for t, n, i, sc, c in STOCKS + ETFS}
INDEX = {"us": "^GSPC"}
INDEX_NAME = {"us": "S&P500"}
ALL = [x[0] for x in STOCKS + ETFS]
SECTORS = ["기술", "커뮤니케이션", "소비", "금융", "헬스케어", "에너지·산업", "ETF"]
PERIODS = {"1주": {"days": 5, "offset": pd.DateOffset(weeks=1)}, "1개월": {"days": 21, "offset": pd.DateOffset(months=1)}}


def mkt(t: str) -> str:
    return "us"


# ------------------------------------------------------------------ 데이터
# 공정한 종목 목록: 그 달에 실제로 S&P500에 들어 있던 종목(나중에 빠지거나 사라진 종목 포함).
# 출처: github.com/fja05680/sp500 (MIT). 저장소에 사본(data/)을 두고, 최신판을 받을 수 있으면 그것을 쓴다.
MEMBERS_URL = "https://raw.githubusercontent.com/fja05680/sp500/master/S%26P%20500%20Historical%20Components%20%26%20Changes%20(Updated).csv"
DATA_START = "2015-06-01"


@st.cache_data(ttl=60 * 60 * 24, show_spinner=False)
def load_members() -> pd.DataFrame:
    base = pd.read_csv("data/sp500_members.csv", parse_dates=["date"])
    try:
        new = pd.read_csv(MEMBERS_URL, parse_dates=["date"])
        new = new[new["date"] >= "2015-01-01"]
        if len(new) >= len(base):
            base = new
    except Exception:  # noqa: BLE001
        pass
    return base.sort_values("date").set_index("date")


MEMBERS = load_members()
SP_NAMES = pd.read_csv("data/sp500_names.csv").set_index("t")


def yt(t: str) -> str:
    return t.replace(".", "-")


def members(d: pd.Timestamp) -> list:
    row = MEMBERS[MEMBERS.index <= d]
    return [yt(t) for t in (row.iloc[-1] if len(row) else MEMBERS.iloc[0])["tickers"].split(",")]


UNIVERSE = sorted({yt(t) for x in MEMBERS["tickers"] for t in x.split(",")})


def nm(t: str) -> str:
    if t in INFO:
        return INFO[t]["name"]
    k = t.replace("-", ".")
    return str(SP_NAMES.loc[k, "name"]) if k in SP_NAMES.index else t


@st.cache_data(ttl=60 * 60 * 6, show_spinner="주가 불러오는 중... (처음엔 1~2분 걸려요)")
def load_real() -> pd.DataFrame:
    import yfinance as yf

    want = sorted(set(ALL) | set(UNIVERSE)) + list(INDEX.values())
    px = yf.download(want, start=DATA_START, auto_adjust=True, progress=False, threads=True)["Close"]
    px = px.dropna(axis=1, how="all").dropna(how="all")
    if px.shape[1] < 300 or len(px) < 500:
        raise RuntimeError("받아온 기록이 너무 적어요.")
    return px.astype("float32")


@st.cache_data
def load_demo() -> pd.DataFrame:
    rng = np.random.default_rng(7)
    days = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=252 * 10)
    cols = ALL + list(INDEX.values())
    n = len(cols)
    market = rng.normal(0.0003, 0.009, len(days))[:, None]
    r = rng.normal(0.0002, 0.0003, n) + market * rng.uniform(0.6, 1.4, n) + rng.normal(0, 1, (len(days), n)) * rng.uniform(0.008, 0.02, n)
    return pd.DataFrame(100 * np.exp(np.cumsum(r, axis=0)), index=days, columns=cols)


@st.cache_data(ttl=60 * 60, show_spinner=False)
def load_prices():
    try:
        return load_real(), False
    except Exception:  # noqa: BLE001
        return load_demo(), True


prices, demo = load_prices()
AVAIL = [t for t in ALL if t in prices.columns]  # 지도에 보이는 50종목


def series(t: str) -> pd.Series:
    return prices[t].dropna()


def pool(px: pd.DataFrame, d: pd.Timestamp) -> list:
    """그날 고를 수 있는 종목: 그날 S&P500 구성종목 중 주가가 있는 것(연습 데이터면 50종목)."""
    if demo:
        return [t for t in ALL if t in px.columns and not INFO[t]["etf"]]
    return [t for t in members(d) if t in px.columns and pd.notna(px.at[d, t])]


# ------------------------------------------------------------------ AI 매매 규칙 (규칙판)
# 1판(2026-12-18 고정): 매달 첫 거래일, 그날 S&P500 구성종목 중 '1년 흐름'(최근 1개월을 뺀 12개월 수익률)이 가장 강한 10종목을 10만 원씩 산다.
# 고른 과정: 그때의 S&P500 종목으로 후보 5가지를 2016~2022년 기록으로만 비교해 고르고, 2023-12 이후 기록으로 한 번만 시험해 통과했다.
# (예전 0판 = 오늘 기준 대형주 50개 + 예측 모델은, 공정한 종목 목록에서는 지수보다 못해서 버렸다.)
# 규칙이나 종목 목록 방식을 바꾸면 RULE_VERSION을 올리고 README '규칙 변경 이력'에 남긴다. 진짜 기록은 판별로 따로 센다.
RULE_VERSION = "1판"
ALLN = "S&P500 종목 고르게"
RULE_FROZEN = "2026-12-18"
LIVE_START = pd.Timestamp("2027-01-01")
TOPN = 10
AMOUNT = 100_000
FEE = 0.0025  # 사고팔 때 수수료·환전 비용 합계
HOLD = {"3개월": 63, "6개월": 126, "1년": 252}  # 거래일 수
YEARS_BACK = 5
FEATS = ["mom", "r3m", "ma200", "dd", "vol", "mma200"]
FEAT_NAME = {
    "mom": "1년 흐름", "r3m": "3개월 수익률", "ma200": "200일선 위 추세", "dd": "52주 고점 대비",
    "vol": "변동성", "mma200": "S&P500 추세",
}


def firsts_of(px: pd.DataFrame) -> list:
    days = px[INDEX["us"]].dropna().index
    return pd.Series(days, index=days).groupby([days.year, days.month]).first().tolist()


@st.cache_data(show_spinner=False)
def decide(px: pd.DataFrame, day: str) -> pd.DataFrame:
    """day(매달 첫 거래일)에 AI가 살 종목 TOPN개와 근거. 그날까지의 주가만 쓴다."""
    days = px[INDEX["us"]].dropna().index
    d = pd.Timestamp(day)
    i = days.get_loc(d)
    if i < 252:
        return pd.DataFrame()
    hist = px.reindex(days).iloc[: i + 1].ffill(limit=5)  # 그날까지만 잘라서 쓴다
    ts = pool(px, d)
    a, b = hist.iloc[i - 21][ts], hist.iloc[i - 252][ts]
    mom = (a / b - 1).dropna()
    if len(mom) < TOPN:
        return pd.DataFrame()
    top = mom.nlargest(TOPN)
    m = hist[INDEX["us"]]
    rows = []
    for k, (t, v) in enumerate(top.items(), 1):
        sr = hist[t]
        rows.append({"t": t, "rank": k, "score": float(v), "mom": float(v), "r3m": float(sr.iloc[i] / sr.iloc[i - 63] - 1),
                     "ma200": float(sr.iloc[i] / sr.iloc[i - 199: i + 1].mean() - 1), "dd": float(sr.iloc[i] / sr.iloc[i - 251: i + 1].max() - 1),
                     "vol": float(sr.iloc[i - 251: i + 1].pct_change().std() * np.sqrt(252)),
                     "mma200": float(m.iloc[i] / m.iloc[i - 199: i + 1].mean() - 1), "dirs": json.dumps({"mom": 1}), "n_pool": len(mom)})
    return pd.DataFrame(rows)


def months_to_fill(px: pd.DataFrame) -> list:
    start = px.index[-1] - pd.DateOffset(years=YEARS_BACK)
    return [d for d in firsts_of(px) if d >= start]


# ------------------------------------------------------------------ 장부 저장 (구글 시트 ledger 탭, 없으면 이 기기 파일)
TAB = "ledger_v1"  # 규칙 1판부터 새 탭. 예전 'ledger' 탭(0판)은 지우지 않고 그대로 둔다.
COLS = ["매수일", "종목코드", "종목", "순위", "점수", "매수가", "금액", "근거", "지표", "기록방식", "규칙판", "기록시각"]
LOCAL = "ledger_v1_local.csv"


@st.cache_resource(show_spinner=False)
def get_ws():
    try:
        url = st.secrets["SHEET_URL"]
        if "gcp_service_account_json" in st.secrets:
            creds = json.loads(st.secrets["gcp_service_account_json"])
        else:
            creds = dict(st.secrets["gcp_service_account"])
    except Exception:  # noqa: BLE001
        return None
    import gspread

    sh = gspread.service_account_from_dict(creds).open_by_url(url)
    try:
        ws = sh.worksheet(TAB)
    except gspread.WorksheetNotFound:
        ws = sh.add_worksheet(TAB, rows=1500, cols=len(COLS))
    if ws.row_values(1) != COLS:
        ws.update([COLS], "A1")
    return ws


@st.cache_data(ttl=300, show_spinner=False)
def load_ledger() -> pd.DataFrame:
    try:
        ws = get_ws()
    except Exception:  # noqa: BLE001
        ws = None
    if ws is not None:
        df = pd.DataFrame(ws.get_all_records())
    else:
        try:
            df = pd.read_csv(LOCAL)
        except FileNotFoundError:
            df = pd.DataFrame(columns=COLS)
    return df if len(df) else pd.DataFrame(columns=COLS)


def sync_ledger() -> str | None:
    """아직 기록 안 된 달의 AI 매수를 계산해 덧붙인다. 처음 만들 때는 '과거 재현', 그 뒤로는 '실시간'."""
    if demo:
        return None
    led = load_ledger()
    have = set(led["매수일"].astype(str)) if len(led) else set()
    first_time = not have
    now = pd.Timestamp.now(tz="Asia/Seoul").strftime("%Y-%m-%d %H:%M")
    rows = []
    for d in months_to_fill(prices):
        if str(d.date()) in have:
            continue
        pick = decide(prices, str(d.date()))
        live = not first_time and d >= LIVE_START and d >= pd.Timestamp.now() - pd.Timedelta(days=40)
        mode = "실시간" if live else "과거 재현"
        for _, r in pick.iterrows():
            snap = {k: (None if pd.isna(r[k]) else round(float(r[k]), 4)) for k in FEATS}
            rows.append([str(d.date()), r["t"], nm(r["t"]), int(r["rank"]), round(float(r["score"]), 4),
                         round(float(prices[r["t"]].loc[d]), 4), AMOUNT, r["dirs"], json.dumps(snap), mode, RULE_VERSION, now])
    if not rows:
        return None
    try:
        ws = get_ws()
        if ws is not None:
            ws.append_rows(rows, value_input_option="RAW")
        else:
            pd.concat([led, pd.DataFrame(rows, columns=COLS)]).to_csv(LOCAL, index=False)
    except Exception as e:  # noqa: BLE001
        return f"장부를 저장하지 못했어요: {e}"
    load_ledger.clear()
    return None


# ------------------------------------------------------------------ 채점
def evaluate(led: pd.DataFrame) -> pd.DataFrame:
    """매수마다 3개월·6개월·1년(또는 지금까지) 수익률, S&P500 수익률, 초과수익. 수정주가 비율로 계산한다."""
    days = prices[INDEX["us"]].dropna().index
    idx = prices[INDEX["us"]].reindex(days).ffill()
    full = prices.reindex(days).ffill()
    pools = {}
    out = []
    for _, r in led.iterrows():
        t, d = r["종목코드"], pd.Timestamp(r["매수일"])
        if t not in prices.columns or d not in days:
            continue
        s = full[t]
        i = days.get_loc(d)
        if d not in pools:
            pools[d] = pool(prices, d)
        uni = full[pools[d]]
        row = {"매수일": d, "t": t, "name": nm(t), "rank": r["순위"], "score": r.get("점수", np.nan),
               "dirs": r["근거"], "snap": r["지표"], "mode": r["기록방식"], "ver": r.get("규칙판", RULE_VERSION)}
        for h, n in HOLD.items():
            j = min(i + n, len(days) - 1)
            row[f"{h}_done"] = i + n < len(days)
            row[f"{h}_ret"] = s.iloc[j] / s.iloc[i] * (1 - FEE) - 1
            row[f"{h}_idx"] = idx.iloc[j] / idx.iloc[i] * (1 - FEE) - 1
            g = uni.iloc[j] / uni.iloc[i]
            row[f"{h}_all"] = float(g.mean()) * (1 - FEE) - 1  # 그날 고를 수 있던 종목을 모두 고르게 샀다면
            row[f"{h}_allbeat"] = float((g > idx.iloc[j] / idx.iloc[i]).mean())  # 아무거나 골랐을 때 지수를 이길 확률
            row[f"{h}_end"] = days[j]
        out.append(row)
    return pd.DataFrame(out)


def trust(ev: pd.DataFrame, h: str, mode: str | None = None) -> dict:
    d = ev[ev[f"{h}_done"]]
    if mode:
        d = d[d["mode"] == mode]
    n = len(d)
    if not n:
        return {"n": 0}
    return {
        "n": n, "hit": float((d[f"{h}_ret"] > d[f"{h}_idx"]).mean()), "base_hit": float(d[f"{h}_allbeat"].mean()),
        "up": float((d[f"{h}_ret"] > 0).mean()),
        "excess": float((d[f"{h}_ret"] - d[f"{h}_idx"]).mean()), "excess_all": float((d[f"{h}_ret"] - d[f"{h}_all"]).mean()), "pnl": float(d[f"{h}_ret"].sum() * AMOUNT),
        "idx_pnl": float(d[f"{h}_idx"].sum() * AMOUNT),
    }


@st.cache_data(show_spinner=False)
def nav_curves(px: pd.DataFrame, buys: tuple) -> pd.DataFrame:
    """AI 장부(매달 산 묶음을 1년씩 보유, 같은 비중) vs S&P500 vs 50종목 고르게 보유의 가치 곡선."""
    days = px[INDEX["us"]].dropna().index
    rets = px.reindex(days).ffill().pct_change()
    start = min(pd.Timestamp(d) for d, _ in buys)
    held = pd.DataFrame(0.0, index=days, columns=px.columns)
    for d, t in buys:
        i = days.get_loc(pd.Timestamp(d))
        held.iloc[i + 1 : i + 1 + HOLD["1년"], held.columns.get_loc(t)] += 1
    w = held.div(held.sum(1).replace(0, np.nan), axis=0)
    ai = (w * rets).sum(1, min_count=1)
    mask = pd.DataFrame(np.nan, index=days, columns=px.columns)
    for m in firsts_of(px):
        if m >= start:
            mask.loc[m] = 0.0
            mask.loc[m, pool(px, m)] = 1.0
    mask = mask.loc[start:].ffill().replace(0.0, np.nan)  # 매달 첫날 그 달 구성종목으로 바꿔 고르게 보유
    allw = (rets.loc[start:] * mask.shift(1)).mean(1)
    df = pd.DataFrame({"AI 장부": ai, "S&P500": rets[INDEX["us"]], ALLN: allw}).loc[start:].fillna(0)
    return (1 + df).cumprod()


def mdd(s: pd.Series) -> float:
    return float((s / s.cummax() - 1).min())


def pct(x: float, plus=True) -> str:
    return f"{x * 100:+.1f}%".replace("-0.0%", "0.0%") if plus else f"{x * 100:.0f}%"


def won(x: float) -> str:
    return f"{x:+,.0f}원"


@st.cache_data(show_spinner=False)
def simulate(px: pd.DataFrame, picks: tuple, start: str, amount: float) -> pd.DataFrame:
    """start 달에 amount를 넣고 매달 AI가 고른 종목으로 같은 비중 갈아타기(바뀐 만큼만 비용) vs S&P500 vs 첫 달 그대로."""
    days = px[INDEX["us"]].dropna().index
    rets = px.reindex(days).ffill().pct_change().fillna(0)
    by = {}
    for d, t in picks:
        by.setdefault(pd.Timestamp(d), []).append(t)
    s0 = pd.Timestamp(start)
    rebal = sorted(d for d in by if d >= s0)
    if not rebal:
        return pd.DataFrame()
    one = FEE / 2
    w = pd.Series(0.0, index=px.columns)
    v_ai = amount
    first = pd.Series(0.0, index=px.columns)
    first[by[rebal[0]]] = 1 / len(by[rebal[0]])
    out = []
    for d in days[days >= rebal[0]]:
        if d != rebal[0]:
            r = rets.loc[d]
            g = float((w * r).sum())
            v_ai *= 1 + g
            w = w * (1 + r) / (1 + g) if (1 + g) else w
        if d in by:
            new = pd.Series(0.0, index=px.columns)
            new[by[d]] = 1 / len(by[d])
            v_ai *= 1 - one * float((new - w).abs().sum())
            w = new
        out.append((d, v_ai))
    ai = pd.Series(dict(out))
    idx = px[INDEX["us"]].reindex(days).ffill().loc[rebal[0]:]
    sp = amount * (1 - one) * idx / idx.iloc[0]
    fp = px.reindex(days).ffill().loc[rebal[0]:, first[first > 0].index]
    hold = amount * (1 - one) * (fp / fp.iloc[0]).mean(1)
    return pd.DataFrame({"AI 따라 하기": ai, "S&P500": sp, "첫 달 그대로": hold})


@st.cache_data(ttl=60 * 60 * 24, show_spinner=False)
def earnings_dates(t: str) -> pd.DataFrame:
    try:
        import yfinance as yf

        e = yf.Ticker(t).get_earnings_dates(limit=16)
        if e is None or e.empty:
            return pd.DataFrame()
        e = e.reset_index()
        e.columns = [str(c) for c in e.columns]
        e["date"] = pd.to_datetime(e.iloc[:, 0]).dt.tz_localize(None).dt.normalize()
        return e
    except Exception:  # noqa: BLE001
        return pd.DataFrame()


@st.cache_data(ttl=60 * 60 * 24, show_spinner=False)
def news(name: str, start: str, end: str, n: int = 3) -> list:
    """그 기간의 뉴스 제목 몇 개 (구글 뉴스 검색)."""
    q = f'"{name}" after:{start} before:{end}'
    url = "https://news.google.com/rss/search?" + urllib.parse.urlencode({"q": q, "hl": "ko", "gl": "KR", "ceid": "KR:ko"})
    try:
        r = requests.get(url, timeout=6, headers={"User-Agent": "Mozilla/5.0"})
        root = ET.fromstring(r.content)
        items = []
        for it in root.iter("item"):
            title, link = it.findtext("title") or "", it.findtext("link") or ""
            if title and link.startswith("https://"):
                items.append((title, link))
            if len(items) >= n:
                break
        return items
    except Exception:  # noqa: BLE001
        return []



# ------------------------------------------------------------------ 시장 지도 (히트맵)
MAP_SPAN = {"오늘": 1, "1주": 5, "1개월": 21}


@st.cache_data(ttl=60 * 60 * 24, show_spinner="시가총액 불러오는 중...")
def load_caps() -> dict:
    """시가총액(ETF는 운용자산) $B. 못 받으면 미리 적어 둔 대략값."""
    out = {t: float(INFO[t]["cap"]) for t in ALL}
    try:
        import yfinance as yf
        from concurrent.futures import ThreadPoolExecutor, wait

        def cap(t):
            c = yf.Ticker(t).fast_info.get("marketCap")
            return t, c

        pool = ThreadPoolExecutor(max_workers=10)
        futs = [pool.submit(cap, t) for t in ALL if not INFO[t]["etf"]]
        done, _ = wait(futs, timeout=15)
        pool.shutdown(wait=False, cancel_futures=True)
        for f in done:
            try:
                t, c = f.result()
                if c and c > 0:
                    out[t] = c / 1e9
            except Exception:  # noqa: BLE001
                continue
    except Exception:  # noqa: BLE001
        pass
    return out


def heatmap(span: str, held: set = frozenset()):
    import plotly.graph_objects as go

    n = MAP_SPAN[span]
    caps = load_caps()
    rows = []
    for t in AVAIL:
        s = series(t)
        if len(s) <= n:
            continue
        rows.append((t, INFO[t]["sector"], caps[t], float(s.iloc[-1] / s.iloc[-1 - n] - 1) * 100))
    lim = {"오늘": 3, "1주": 6, "1개월": 12}[span]
    ids = [f"sec:{x}" for x in SECTORS if any(r[1] == x for r in rows)] + [r[0] for r in rows]
    labels = [i[4:] for i in ids[: len(ids) - len(rows)]] + [("★ " if r[0] in held else "") + INFO[r[0]]["name"] for r in rows]
    parents = [""] * (len(ids) - len(rows)) + [f"sec:{r[1]}" for r in rows]
    values = [sum(r[2] for r in rows if r[1] == i[4:]) for i in ids[: len(ids) - len(rows)]] + [r[2] for r in rows]
    colors = [0.0] * (len(ids) - len(rows)) + [max(-lim, min(lim, r[3])) for r in rows]
    text = [""] * (len(ids) - len(rows)) + [f"{r[3]:+.1f}%" for r in rows]
    fig = go.Figure(go.Treemap(
        ids=ids, labels=labels, parents=parents, values=values, branchvalues="total",
        text=text, texttemplate="<b>%{label}</b><br>%{text}", textposition="middle center",
        hovertemplate="<b>%{label}</b> %{text}<extra></extra>",
        marker=dict(colors=colors, cmin=-lim, cmax=lim, cmid=0, line=dict(width=1.5, color="#1f1f1f"),
                    colorscale=[[0, "#C0392B"], [0.42, "#7A2E26"], [0.5, "#3B3B3B"], [0.58, "#2E6B3C"], [1, "#2FA84F"]]),
        textfont=dict(color="#FFFFFF", size=13), tiling=dict(pad=1), pathbar=dict(visible=False),
        root=dict(color="#1f1f1f"), maxdepth=2, sort=True,
        outsidetextfont=dict(color="#E8E8E8", size=11),
    ))
    fig.update_traces(insidetextfont=dict(color="#FFFFFF"))
    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), height=560, paper_bgcolor="#1f1f1f", uniformtext=dict(minsize=9, mode="hide"))
    return fig



# ------------------------------------------------------------------ 임기 비교 (트럼프 1기 vs 2기)
TERMS = {"1기": pd.Timestamp("2017-01-20"), "2기": pd.Timestamp("2025-01-20")}
TERM_DAYS = 1461
TERM_ASSETS = [  # (이름, FRED 코드, 야후 티커, 로그 축)
    ("S&P500", "SP500", "^GSPC", False),
    ("나스닥 종합", "NASDAQCOM", "^IXIC", False),
    ("SCHD (가격)", None, "SCHD", False),
    ("SCHD (배당 포함)", None, "SCHD*", False),
    ("비트코인", "CBBTCUSD", "BTC-USD", True),
    ("이더리움", "CBETHUSD", "ETH-USD", True),
]


@st.cache_data(ttl=60 * 60 * 6, show_spinner="임기 비교 데이터 받는 중...")
def term_data() -> tuple:
    """자산별 일별 종가(2016-12부터). FRED를 먼저 쓰고, 안 되면 야후."""
    out, src = {}, {}
    for name, fred, yh, _ in TERM_ASSETS:
        s = None
        if fred:
            try:
                r = requests.get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={fred}&cosd=2016-12-01", timeout=15,
                                 headers={"User-Agent": "Mozilla/5.0"})
                df = pd.read_csv(pd.io.common.StringIO(r.text))
                df.columns = ["date", "v"]
                s = pd.Series(pd.to_numeric(df["v"], errors="coerce").values, index=pd.to_datetime(df["date"])).dropna()
                if s.index[0] > TERMS["1기"] - pd.Timedelta(days=10):
                    s = None  # 1기 시작이 빠져 있으면 쓰지 않는다
                else:
                    src[name] = "FRED"
            except Exception:  # noqa: BLE001
                s = None
        if s is None and name in ("비트코인", "이더리움"):
            try:
                a = "btc" if name == "비트코인" else "eth"
                r = requests.get("https://community-api.coinmetrics.io/v4/timeseries/asset-metrics",
                                 params={"assets": a, "metrics": "PriceUSD", "start_time": "2016-12-01", "page_size": 10000, "frequency": "1d"}, timeout=20)
                js = r.json()["data"]
                s = pd.Series([float(x["PriceUSD"]) for x in js], index=pd.to_datetime([x["time"][:10] for x in js])).dropna()
                src[name] = "Coin Metrics"
            except Exception:  # noqa: BLE001
                s = None
        if s is None:
            try:
                import yfinance as yf

                adj = yh.endswith("*")
                h = yf.Ticker(yh.rstrip("*")).history(start="2016-12-01", auto_adjust=adj)
                s = h["Close"].dropna()
                s.index = s.index.tz_localize(None).normalize()
                src[name] = "Yahoo"
            except Exception:  # noqa: BLE001
                s = None
        if s is not None and len(s):
            out[name] = s
    return out, src


def term_paths(s: pd.Series) -> dict:
    """임기별로 (진행률 0~100, 첫날 대비 비율). 기준값 = 임기 시작일 당일 또는 직전 종가."""
    res = {}
    for k, t0 in TERMS.items():
        base = s.loc[:t0]
        if base.empty:
            continue
        b = float(base.iloc[-1])
        seg = s.loc[t0 + pd.Timedelta(days=1): t0 + pd.Timedelta(days=TERM_DAYS)]
        prog = (seg.index - t0).days / TERM_DAYS * 100
        res[k] = pd.DataFrame({"진행률": np.r_[0.0, prog], "비율": np.r_[1.0, seg.values / b]})
    return res


def shape_all(paths: dict, nows: dict) -> dict:
    """추세 모양: 1기는 임기 전체의 최저 = 0, 최고 = 100(로그값 기준).
    2기는 지금까지의 최저·최고가 1기의 같은 구간 최저·최고와 겹치도록 늘이거나 줄인다(시작 가격 차이를 없앰)."""
    out = {}
    a = paths.get("1기")
    if a is None:
        return {k: np.log(d["비율"]) * 0 for k, d in paths.items()}
    la = np.log(a["비율"])
    lo, hi = float(la.min()), float(la.max())
    sa = (la - lo) / (hi - lo if hi > lo else 1) * 100
    out["1기"] = sa
    wa = sa[a["진행률"] <= nows["1기"]]
    if "2기" in paths:
        b = paths["2기"]
        lb = np.log(b["비율"])
        wb = lb[b["진행률"] <= nows["2기"]]
        b_lo, b_hi = float(wb.min()), float(wb.max())
        out["2기"] = (lb - b_lo) / (b_hi - b_lo if b_hi > b_lo else 1) * (float(wa.max()) - float(wa.min())) + float(wa.min())
    return out


def term_chart(name: str, paths: dict, nows: dict, log: bool, shape: bool = False):
    now_p = nows["2기"]
    sc = shape_all(paths, nows)
    rows = []
    for k, d in paths.items():
        rows.append(d.assign(임기=k, 모양=sc[k]))
    df = pd.concat(rows)
    df["수익률"] = (df["비율"] - 1) * 100
    df["지수"] = df["비율"] * 100
    if shape:
        log = False
    yf_ = "모양" if shape else "지수" if log else "수익률"
    ytitle = "추세 (0~100)" if shape else "첫날 = 100 (로그)" if log else "첫날 대비(%)"
    color = alt.Color("임기:N", scale=alt.Scale(domain=["1기", "2기"], range=["#9C978C", T["accent"]]), legend=None)
    y = alt.Y(f"{yf_}:Q", title=ytitle, scale=alt.Scale(type="log") if log else alt.Scale(zero=False))
    base = alt.Chart(df).encode(x=alt.X("진행률:Q", title="임기 진행률", scale=alt.Scale(domain=[0, 100])), y=y, color=color)
    lines = base.mark_line(strokeWidth=1.8, clip=True)
    zero = alt.Chart(pd.DataFrame({"v": [100.0 if log else 0.0]})).mark_rule(color=T["line"]).encode(y=alt.Y("v:Q"))
    now = alt.Chart(pd.DataFrame({"x": [now_p]})).mark_rule(color=T["ink"], strokeDash=[4, 3]).encode(x="x:Q")
    now_t = alt.Chart(pd.DataFrame({"x": [now_p], "t": ["현재"]})).mark_text(dy=4, dx=16, fontWeight="bold", color=T["ink"]).encode(
        x="x:Q", y=alt.value(8), text="t:N")
    pts = []
    for k, d in paths.items():
        dd = d[d["진행률"] <= nows[k]]
        if len(dd):
            r = dd.iloc[-1]
            m = float(sc[k].loc[dd.index[-1]])
            pts.append({"임기": k, "진행률": float(r["진행률"]), "수익률": (r["비율"] - 1) * 100, "지수": r["비율"] * 100, "모양": m,
                        "lab": f"{m:.0f}" if shape else f"{(r['비율'] - 1) * 100:+.1f}%"})
    P = pd.DataFrame(pts)
    dots = alt.Chart(P).mark_point(filled=True, size=60).encode(x="진행률:Q", y=y, color=color)
    labs = (alt.Chart(P[P["임기"] == "2기"]).mark_text(align="left", dx=6, dy=-9, fontWeight="bold", fontSize=12).encode(x="진행률:Q", y=y, text="lab:N", color=color)
            + alt.Chart(P[P["임기"] == "1기"]).mark_text(align="left", dx=6, dy=10, fontWeight="bold", fontSize=12).encode(x="진행률:Q", y=y, text="lab:N", color=color))
    layers = lines + now + now_t + dots + labs if shape else lines + zero + now + now_t + dots + labs
    return layers.properties(height=210).configure_view(strokeWidth=0)


def peak_shift(paths: dict, now_p: float) -> float:
    """2기 고점 시점을 1기 고점 시점(같은 구간 안)에 맞추려면 2기를 얼마나 옮겨야 하나."""
    a, b = paths["1기"], paths["2기"]
    p2 = float(b.loc[b["비율"].idxmax(), "진행률"])
    w = a[a["진행률"] <= min(100, now_p + 15)]
    p1 = float(w.loc[w["비율"].idxmax(), "진행률"])
    return p1 - p2


def term_summary(name: str, paths: dict, nows: dict) -> str:
    if "1기" not in paths or "2기" not in paths:
        return f"<b>{name}</b>: 데이터가 부족해요."
    a, b = paths["1기"], paths["2기"]
    now_p = nows["2기"]
    r1 = float(a[a["진행률"] <= nows["1기"]]["비율"].iloc[-1] - 1)
    r2 = float(b["비율"].iloc[-1] - 1)
    lo = max(0.0, float(b["진행률"].min()))
    grid = np.arange(lo, now_p, 0.5)
    ya = np.interp(grid, a["진행률"], np.log(a["비율"]))
    yb = np.interp(grid, b["진행률"], np.log(b["비율"]))
    corr = float(np.corrcoef(ya, yb)[0, 1]) if len(grid) > 5 else np.nan
    same_sign = np.sign(r1) == np.sign(r2)
    close = abs(r1 - r2) < max(0.1, 0.5 * abs(r1))
    if same_sign and close and corr > 0.5:
        verdict = "<b>비슷하게</b> 흘러가고 있어요"
    elif same_sign:
        verdict = "방향은 같지만 <b>크기가 달라요</b>"
    else:
        verdict = "<b>다르게</b> 흘러가고 있어요"
    shape = "흐름 모양도 닮았어요" if corr > 0.5 else "흐름 모양은 꽤 달라요" if corr < 0.2 else "흐름 모양은 조금 닮았어요"
    return f"<b>{name}</b>: 1기 같은 지점 {pct(r1)}, 2기 지금 {pct(r2)}. {verdict}. {shape}(닮은 정도 {corr:.2f})."


def why_lines(r: pd.Series, h: str) -> list:
    """결과 분석: S&P500 대비, 맞은 지표·틀린 지표, 크게 움직인 날의 실적 발표와 뉴스."""
    t, name = r["t"], r["name"]
    ret, ix = r[f"{h}_ret"], r[f"{h}_idx"]
    ex = ret - ix
    lines = []
    if ex > 0 and abs(ex) > abs(ix):
        lines.append(f"같은 기간 S&P500 {pct(ix)}, {name} {pct(ret)}. <b>종목 자체의 힘</b>으로 지수를 {pct(ex)}p 이겼어요.")
    elif ex > 0:
        lines.append(f"같은 기간 S&P500 {pct(ix)}, {name} {pct(ret)}. 시장을 따라 오르면서 지수보다 {pct(ex)}p 더 벌었어요.")
    else:
        lines.append(f"같은 기간 S&P500 {pct(ix)}, {name} {pct(ret)}. 지수보다 {pct(-ex)}p <b>뒤처졌어요</b>.")
    try:
        dirs = json.loads(r["dirs"])
    except Exception:  # noqa: BLE001
        dirs = {}
    sign = 1 if ex > 0 else -1
    right = [FEAT_NAME[k] for k, v in dirs.items() if v == sign and k in FEAT_NAME]
    wrong = [FEAT_NAME[k] for k, v in dirs.items() if v == -sign and k in FEAT_NAME]
    if right or wrong:
        lines.append(f"맞은 지표: <b>{', '.join(right) or '없음'}</b> · 틀린 지표: {', '.join(wrong) or '없음'}")
    seg = series(t).loc[r["매수일"]: r[f"{h}_end"]].pct_change().dropna()
    if len(seg):
        e = earnings_dates(t)
        for d in sorted(seg.abs().nlargest(2).index):
            txt = f"<b>{d:%Y.%m.%d}</b> 하루 {pct(seg[d])}"
            if len(e) and ((e["date"] - d).abs() <= pd.Timedelta(days=2)).any():
                hit = e.loc[(e["date"] - d).abs().idxmin()]
                sp = hit.get("Surprise(%)")
                txt += " · 실적 발표" + (f"(예상보다 {'좋음' if sp > 0 else '나쁨'} {sp:+.1f}%)" if pd.notna(sp) else "")
            heads = news(name, str((d - pd.Timedelta(days=2)).date()), str((d + pd.Timedelta(days=2)).date()), 2)
            if heads:
                txt += "<br>" + "<br>".join(f"· <a href='{l}' target='_blank'>{hh.replace('<', '&lt;')}</a>" for hh, l in heads)
            lines.append(txt)
    return lines


def reason_lines(r: pd.Series) -> list:
    """산 날 기록한 근거를 쉬운 말로."""
    try:
        v = json.loads(r["snap"])
        dirs = json.loads(r["dirs"])
    except Exception:  # noqa: BLE001
        return []
    out = []
    if v.get("mom") is not None:
        out.append(f"1년 모멘텀 {pct(v['mom'])}" + (", 200일선 위 상승 추세" if (v.get("ma200") or 0) > 0 else ", 200일선 아래"))
    if v.get("dd") is not None:
        out.append(f"52주 고점 대비 {pct(v['dd'])}, 변동성 연 {v['vol'] * 100:.0f}%" if v.get("vol") is not None else f"52주 고점 대비 {pct(v['dd'])}")
    if v.get("mma200") is not None:
        out.append("S&P500도 200일선 위(시장 환경 좋음)" if v["mma200"] > 0 else "S&P500은 200일선 아래(시장 환경 약함)")
    plus = [FEAT_NAME[k] for k, d in dirs.items() if d > 0 and k in FEAT_NAME]
    if plus:
        out.append(f"가산점을 준 지표: {', '.join(plus)}")
    return out


def cell_class(ret: float, done: bool) -> str:
    return ("pos" if ret > 0 else "neg") + ("" if done else " live")


# ------------------------------------------------------------------ 화면
if demo:
    st.warning("실제 주가를 불러오지 못해서 무작위 연습용 데이터를 보여 주고 있어요. 이 상태에서는 장부에 저장하지 않아요.")

err = sync_ledger()
if err:
    st.error(err)
led = load_ledger()
if demo or led.empty:  # 연습용 데이터일 때는 저장하지 않고 화면에만 계산해서 보여 준다
    rows = []
    for d in months_to_fill(prices):
        pick = decide(prices, str(d.date()))
        for _, r in pick.iterrows():
            rows.append({"매수일": str(d.date()), "종목코드": r["t"], "순위": r["rank"], "점수": r["score"], "근거": r["dirs"],
                         "지표": json.dumps({k: (None if pd.isna(r[k]) else float(r[k])) for k in FEATS}), "기록방식": "과거 재현"})
    led = pd.DataFrame(rows)
ev = evaluate(led) if len(led) else pd.DataFrame()

tab1, tab2, tab3, tab4 = st.tabs([":material/table_view: 장부", ":material/verified: 성적", ":material/grid_view: 지도", ":material/compare_arrows: 트럼프 비교"])

with tab1:
    page_header("매매 장부", f"AI 규칙 {RULE_VERSION} · 매달 {TOPN}종목 × {AMOUNT // 10000}만 원", "table_view")
    if ev.empty:
        st.info("아직 장부가 비어 있어요.")
        st.stop()
    # ---- 계산기: 그 달에 AI를 따라 넣었다면 지금 얼마?
    months_all = sorted(ev["매수일"].unique())
    mopt = {f"{pd.Timestamp(m):%Y년 %m월}": m for m in months_all}
    dflt = next((k for k, m in mopt.items() if pd.Timestamp(m).year == pd.Timestamp.now().year), list(mopt)[0])
    st.markdown("<div class='lab2'>언제, 얼마를 AI 말대로 넣었다면?</div>", unsafe_allow_html=True)
    with st.container(horizontal=True, key="calc_row"):
        start = mopt[st.selectbox("시작 달", list(mopt), index=list(mopt).index(dflt), key="start", label_visibility="collapsed", width=150)]
        amount = st.number_input("금액(만 원)", min_value=10, max_value=100000, value=100, step=10, key="amt", label_visibility="collapsed", width=118) * 10000
        st.markdown("<div style='padding-top:8px;color:#55514A;font-weight:700'>만 원</div>", unsafe_allow_html=True)
    sim = simulate(prices, tuple(zip(led["매수일"].astype(str), led["종목코드"])), str(pd.Timestamp(start).date()), float(amount))
    if not sim.empty:
        last = sim.iloc[-1]
        cells = []
        for k, color in [("AI 따라 하기", T["accent"]), ("S&P500", T["ink"]), ("첫 달 그대로", T["gold"])]:
            v = float(last[k])
            cells.append(f"<div class='cardx big'><div class='lab'>{k}</div><div class='num' style='color:{color}'>{v / 10000:,.0f}<span style='font-size:.9rem'>만 원</span></div>"
                         f"<div class='sub'>{pct(v / amount - 1)}<br>{(v - amount) / 10000:+,.1f}만 원</div></div>")
        st.markdown("<div class='trio'>" + "".join(cells) + "</div>", unsafe_allow_html=True)
        diff = float(last["AI 따라 하기"] - last["S&P500"])
        st.markdown(f"<div class='note'>{pd.Timestamp(start):%Y년 %m월}부터 지금까지 AI가 S&P500보다 <b>{abs(diff):,.0f}원 {'더 벌었어요' if diff > 0 else '덜 벌었어요'}</b>. "
                    f"{'<b>주의: ' + f'{LIVE_START:%Y년 %m월} 이전은 과거 재현이라 실제보다 좋게 나와요.</b> ' if pd.Timestamp(start) < LIVE_START else ''}"
                    f"AI 따라 하기 = 매달 AI가 고른 10종목으로 같은 비중 갈아타기(수수료·환전 반영, 세금 전) · 첫 달 그대로 = 첫 달 10종목을 계속 보유</div>",
                    unsafe_allow_html=True)
        sc = sim.reset_index().melt(sim.reset_index().columns[0], var_name="구분", value_name="금액")
        sc.columns = ["날짜", "구분", "금액"]
        st.altair_chart(alt.Chart(sc).mark_line(strokeWidth=2)
                        .encode(x=alt.X("날짜:T", title=None, axis=alt.Axis(format="%y.%m", grid=False)),
                                y=alt.Y("금액:Q", title=None, scale=alt.Scale(zero=False), axis=alt.Axis(labelExpr="format(datum.value / 10000, ',.0f') + '만'")),
                                color=alt.Color("구분:N", scale=alt.Scale(domain=["AI 따라 하기", "S&P500", "첫 달 그대로"], range=[T["accent"], T["ink"], T["gold"]]),
                                                legend=None),
                                tooltip=[alt.Tooltip("날짜:T", format="%Y-%m-%d"), "구분:N", alt.Tooltip("금액:Q", format=",.0f")])
                        .properties(height=200).configure_view(strokeWidth=0), width="stretch")
    st.markdown("<div class='lab2' style='margin-top:6px'>AI 신뢰 점수 · 매달 산 종목을 보유 기간별로 채점</div>", unsafe_allow_html=True)
    h = st.segmented_control("보유 기간", list(HOLD), default="1년", key="h", label_visibility="collapsed", width="stretch") or "1년"
    curve = nav_curves(prices, tuple(zip(ev["매수일"].dt.strftime("%Y-%m-%d"), ev["t"])))
    m_ai, m_ix = mdd(curve["AI 장부"]), mdd(curve["S&P500"])

    def trio(x: dict) -> str:
        cells = [
            (f"{h} 적중률", pct(x["hit"], False), T["accent"], f"S&P500 이긴 비율<br>아무거나 고르면 {pct(x['base_hit'], False)}"),
            ("S&P500 대비", f"{x['excess'] * 100:+.1f}%p", T["sage"] if x["excess"] > 0 else T["red"], "건당 평균<br>초과수익(비용 후)"),
            ("전체 대비", f"{x['excess_all'] * 100:+.1f}%p", T["sage"] if x["excess_all"] > 0 else T["red"], "S&P500 종목 전체를<br>고르게 산 것보다"),
        ]
        return "<div class='trio'>" + "".join(
            f"<div class='cardx big'><div class='lab'>{a}</div><div class='num' style='color:{c}'>{b}</div><div class='sub'>{s}</div></div>"
            for a, b, c, s in cells) + "</div>"

    live = trust(ev, h, "실시간")
    st.markdown(f"<div class='lab2'>진짜 기록 · 규칙 {RULE_VERSION} · {LIVE_START.year}년 {LIVE_START.month}월부터</div>", unsafe_allow_html=True)
    if live["n"]:
        st.markdown(trio(live), unsafe_allow_html=True)
    else:
        first = LIVE_START + pd.DateOffset(months={"3개월": 3, "6개월": 6, "1년": 12}[h])
        st.markdown(f"<div class='cardx' style='text-align:center'><b>아직 채점 전이에요</b><br>"
                    f"<span class='note'>{LIVE_START:%Y년 %m월} 첫 거래일에 첫 매수, {h} 성적은 {first:%Y년 %m월}부터 나와요. "
                    "이 기록만 AI가 앞날을 모르는 상태에서 고른 진짜 성적이에요.</span></div>", unsafe_allow_html=True)
    st.markdown(f"<div class='note'>규칙 {RULE_VERSION}: 매달 첫 거래일, 그달 S&P500에 들어 있는 약 500종목 중 <b>1년 흐름(최근 1개월 뺀 12개월 수익률)이 가장 강한 10종목</b>을 "
                "10만 원씩 사서 1년 보유해요. 성적 탭의 '함정 점검'에 이 규칙을 고른 과정이 있어요.</div>", unsafe_allow_html=True)
    tr = trust(ev, h, "과거 재현")
    if tr["n"]:
        st.markdown("<div class='lab2' style='margin-top:6px'>과거 재현 · 참고용</div>", unsafe_allow_html=True)
        st.markdown(trio(tr), unsafe_allow_html=True)
        st.markdown("<div class='note'>과거 재현도 그때의 S&P500 종목에서 공정하게 골랐지만, 규칙을 고를 때 이 기간을 보고 골랐기 때문에 실제보다 조금 좋게 나올 수 있어요. 판단은 진짜 기록으로 하세요.</div>", unsafe_allow_html=True)

    months = sorted(ev["매수일"].unique(), reverse=True)
    show_all = st.toggle("5년 전체 보기", key="all_months")
    shown = months if show_all else months[:12]
    sub = ev[ev["매수일"].isin(shown)]
    order = sub.groupby("t")["매수일"].agg(["max", "size"]).sort_values(["max", "size"], ascending=False).index
    head = "".join(f"<td>{pd.Timestamp(m):%y.%m}</td>" for m in shown)
    body = ""
    for t in order:
        tds = ""
        for m in shown:
            x = sub[(sub["t"] == t) & (sub["매수일"] == m)]
            if len(x):
                r = x.iloc[0]
                tds += f"<td class='{cell_class(r[f'{h}_ret'], r[f'{h}_done'])}'>{r[f'{h}_ret'] * 100:+.0f}%</td>"
            else:
                tds += "<td></td>"
        body += f"<tr><th><b>{nm(t)}</b><span>{t}</span></th>{tds}</tr>"
    st.markdown(f"<div class='tbl'><table><thead><tr><th>종목 \\ 매수월</th>{head}</tr></thead><tbody>{body}</tbody></table></div>"
                f"<div class='note'>초록 = 이익 · 빨강 = 손실 · 흰 칸 = 아직 {h}이 안 됨(지금까지) · 옆으로 밀면 과거 달</div>",
                unsafe_allow_html=True)

    st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
    mlab = {f"{pd.Timestamp(m):%Y년 %m월} 매수": m for m in months}
    msel = mlab[st.selectbox("매수월", list(mlab), key="msel", label_visibility="collapsed")]
    picks = ev[ev["매수일"] == msel].sort_values("rank")
    plab = {f"{int(r['rank'])}위 {r['name']} · {'결과' if r[f'{h}_done'] else '지금까지'} {pct(r[f'{h}_ret'])}": i for i, r in picks.iterrows()}
    r = picks.loc[plab[st.selectbox("종목", list(plab), key="psel", label_visibility="collapsed")]]
    tag = f"<span class='tag'>{r['mode']}</span>"
    body = (f"<h4>{r['name']} · {pd.Timestamp(r['매수일']):%Y.%m} 매수 {tag}</h4>"
            f"<b>왜 샀나 (산 날 기록)</b><br>" + "<br>".join(f"· {x}" for x in reason_lines(r))
            + f"<br>그달 S&P500 종목 중 1년 흐름 {int(r['rank'])}위")
    head2 = f"결과 분석 ({h}, {'확정' if r[f'{h}_done'] else '아직 진행 중'}: {pct(r[f'{h}_ret'])}, {won(r[f'{h}_ret'] * AMOUNT)})"
    body += f"<br><br><b>{head2}</b><br>" + "<br>".join(f"· {x}" for x in why_lines(r, h))
    st.markdown(f"<div class='cardx why'>{body}</div>", unsafe_allow_html=True)
    st.markdown("<div class='note'>과거 재현은 지금 살아남은 대형주로만 계산해 실제보다 좋게 나올 수 있어요. 진짜 신뢰는 실시간 기록으로 판단하세요. 투자 권유가 아니에요.</div>",
                unsafe_allow_html=True)

with tab2:
    page_header("성적", "신뢰 점수", "verified")
    st.markdown("<div class='lab2'>누적 수익률(%) · 과거 5년 재현(참고용)</div>", unsafe_allow_html=True)
    c = curve.reset_index().melt("Date" if "Date" in curve.reset_index().columns else curve.reset_index().columns[0], var_name="구분", value_name="가치")
    c.columns = ["날짜", "구분", "가치"]
    c["가치"] = (c["가치"] - 1) * 100
    ch = (alt.Chart(c).mark_line(strokeWidth=2)
          .encode(x=alt.X("날짜:T", title=None, axis=alt.Axis(format="%y", grid=False)),
                  y=alt.Y("가치:Q", title=None, axis=alt.Axis(format="+.0f")),
                  color=alt.Color("구분:N", scale=alt.Scale(domain=["AI 장부", "S&P500", ALLN], range=[T["accent"], T["ink"], T["gold"]]),
                                  legend=None),
                  tooltip=[alt.Tooltip("날짜:T", format="%Y-%m-%d"), "구분:N", alt.Tooltip("가치:Q", format="+.1f")])
          .properties(height=260).configure_view(strokeWidth=0))
    st.altair_chart(ch, width="stretch")
    heads = ["보유", "건수", "적중률", "아무거나<br>고르면", "S&P500<br>대비", "고르게<br>산 것 대비", "손익<br>합계"]
    for mode, lab in [("실시간", f"진짜 기록 · 규칙 {RULE_VERSION}({RULE_FROZEN} 고정)"), ("과거 재현", "과거 재현 · 참고용")]:
        rows = []
        for hh in HOLD:
            x = trust(ev, hh, mode)
            if x["n"]:
                rows.append([hh, f"{x['n']}건", pct(x["hit"], False), pct(x["base_hit"], False), f"{x['excess'] * 100:+.1f}%p", f"{x['excess_all'] * 100:+.1f}%p",
                             f"{x['pnl'] / 10000:+,.0f}만"])
        st.markdown(f"<div class='lab2' style='margin-top:8px'>{lab}</div>", unsafe_allow_html=True)
        if not rows:
            st.markdown(f"<div class='note'>아직 채점된 건이 없어요. {LIVE_START:%Y년 %m월}부터 쌓여요.</div>", unsafe_allow_html=True)
            continue
        st.markdown("<div class='tbl'><table class='plain'><thead><tr>" + "".join(f"<td>{c}</td>" for c in heads) + "</tr></thead><tbody>"
                    + "".join("<tr>" + "".join(f"<td>{v}</td>" for v in row) + "</tr>" for row in rows) + "</tbody></table></div>",
                    unsafe_allow_html=True)
    st.markdown("<div class='cardx why' style='margin-top:10px'><b style='font-size:1rem'>함정 점검</b><br>"
                "· <b>미래 정보</b>: 매달 판단은 그날까지의 주가만 써요. <span class='pos'>통과</span><br>"
                "· <b>종목 목록</b>: 오늘의 인기 종목이 아니라, 그 달에 실제로 S&P500에 있던 약 500종목(나중에 빠지거나 사라진 종목 포함)에서 골라요. "
                "<span class='pos'>통과</span> 다만 2016~2018년 종목의 약 20%는 무료 자료에 주가가 없어 빠졌어요. <span class='neg'>한계</span><br>"
                "· <b>결과 보고 고치기</b>: 고르는 방법 후보 5가지를 2016~2022년 기록으로만 비교해 고르고, 2023년 12월 이후 기록으로 한 번만 시험했어요. "
                f"규칙은 {RULE_FROZEN}에 고정했고, 바꾸면 새 판으로 따로 세요. <span class='pos'>통과</span><br>"
                "· <b>적중의 뜻</b>: 오르기만 하면 맞은 걸로 치면 오르는 장에선 누구나 높게 나와요. 그래서 'S&P500보다 더 올랐나'로 채점하고, 아무 종목이나 골랐을 때의 확률과 나란히 보여 줘요.<br>"
                "· <b>남은 위험</b>: 1년 흐름이 강한 종목은 한꺼번에 꺾일 때가 있어요(예: 2018년, 2025년 일부). 몇 년씩 지수에 질 수도 있어요.</div>",
                unsafe_allow_html=True)
    st.markdown(f"<div class='note'>최대 낙폭: AI 장부 {m_ai * 100:.0f}% · S&P500 {m_ix * 100:.0f}% · 고르게 {mdd(curve[ALLN]) * 100:.0f}%<br>"
                "손익은 건당 10만 원 기준, 수수료·환전 0.25% 반영, 세금 전. 실시간 기록이 1년 넘게 쌓여야 의미가 커요.</div>",
                unsafe_allow_html=True)

with tab3:
    page_header("시장 지도", "종목 보기", "grid_view")
    span = st.segmented_control("지도 기간", list(MAP_SPAN), default="오늘", label_visibility="collapsed", width="stretch", key="span") or "오늘"
    held_now = set(ev.loc[~ev["1년_done"], "t"]) if len(ev) else set()
    mk = f"map_{span}_{st.session_state.get('map_n', 0)}"
    evm = st.plotly_chart(heatmap(span, held_now), key=mk, on_select="rerun", selection_mode="points",
                          config={"displayModeBar": False, "scrollZoom": False}, width="stretch")
    pts = evm.get("selection", {}).get("points", []) if evm else []
    if pts:
        hit = next((x.get("id") for x in pts if x.get("id") in INFO), None)
        if hit:
            st.session_state["map_pick"] = hit
        st.session_state["map_n"] = st.session_state.get("map_n", 0) + 1
        st.rerun()
    st.markdown("<div class='note' style='margin:-6px 0 12px'>칸 크기 = 시가총액(ETF는 운용자산) · 색 = 등락률 · ★ = AI가 지금 보유 중. 칸을 누르면 아래에 그 종목의 AI 매수 기록이 나와요.</div>",
                unsafe_allow_html=True)
    t = st.session_state.get("map_pick", "NVDA" if "NVDA" in AVAIL else AVAIL[0])
    s = series(t).iloc[-252:]
    df = s.rename("주가").reset_index()
    df.columns = ["날짜", "주가"]
    st.markdown(f"<div style='font-weight:800;font-size:1.1rem;text-align:center'>{INFO[t]['name']} <span style='color:{T['ink3']};font-weight:600;font-size:.85rem'>{t} · {INFO[t]['intro']}</span></div>",
                unsafe_allow_html=True)
    st.altair_chart(alt.Chart(df).mark_line(color=T["accent"], strokeWidth=2)
                    .encode(x=alt.X("날짜:T", title=None, axis=alt.Axis(format="%y.%m", grid=False)),
                            y=alt.Y("주가:Q", title=None, scale=alt.Scale(zero=False)))
                    .properties(height=180).configure_view(strokeWidth=0), width="stretch")
    mine = ev[ev["t"] == t].sort_values("매수일", ascending=False) if len(ev) else ev
    if len(mine):
        items = "".join(
            f"<div class='res'><div>{pd.Timestamp(r['매수일']):%Y.%m} 매수 · {int(r['rank'])}위</div>"
            f"<div><span class='chip {'ok' if r['1년_ret'] > 0 else 'no'}'>{'1년' if r['1년_done'] else '지금까지'} {pct(r['1년_ret'])}</span></div></div>"
            for _, r in mine.head(12).iterrows())
        st.markdown(f"<div class='cardx'><div class='lab' style='margin-bottom:6px'>AI가 산 기록 {len(mine)}번 (최근 12번)</div>{items}</div>",
                    unsafe_allow_html=True)
    else:
        st.markdown("<div class='note'>최근 5년 동안 AI가 이 종목을 산 적은 없어요.</div>", unsafe_allow_html=True)

with tab4:
    page_header("트럼프 1기 vs 2기", "임기 비교", "compare_arrows")
    data, src = term_data()
    if not data and demo:  # 연습용: 실제 데이터를 못 받을 때만
        rng = np.random.default_rng(1)
        dd = pd.bdate_range("2016-12-01", pd.Timestamp.now())
        for name, _, _, log in TERM_ASSETS:
            v = 0.035 if log else 0.01
            data[name] = pd.Series(100 * np.exp(np.cumsum(rng.normal(0.0004, v, len(dd)))), index=dd)
        src = {"x": "연습용 무작위"}
    now_p = (pd.Timestamp.now().normalize() - TERMS["2기"]).days / TERM_DAYS * 100
    same_day = TERMS["1기"] + pd.Timedelta(days=round(now_p / 100 * TERM_DAYS))
    st.markdown(f"<div class='note' style='margin-bottom:8px'>임기 첫날 = 0, 마지막 날 = 100. 지금은 <b>{now_p:.1f}</b> 지점이고, 1기의 같은 지점은 {same_day:%Y-%m-%d}예요. 매일 자동으로 늘어나요.</div>",
                unsafe_allow_html=True)
    view = st.segmented_control("보기", ["추세 모양", "고점 맞춤", "실제 수익률"], default="추세 모양", key="tshape",
                                label_visibility="collapsed", width="stretch") or "추세 모양"
    shape = view != "실제 수익률"
    if view == "고점 맞춤":
        st.markdown("<div class='note' style='margin-bottom:8px'>2기 선을 옆으로 옮겨 2기 고점을 1기 고점과 같은 지점에 맞췄어요(자산마다 매일 자동 계산). "
                    "옮기면 원래보다 닮아 보이기 쉬우니 참고로만 보세요.</div>", unsafe_allow_html=True)
    elif shape:
        st.markdown("<div class='note' style='margin-bottom:8px'>시작 가격이 달라도 모양만 비교하도록 맞췄어요. 1기는 임기 전체의 최저 0 ~ 최고 100, 2기는 지금까지의 최저·최고를 1기 같은 구간의 최저·최고에 겹쳤어요.</div>",
                    unsafe_allow_html=True)
    sums = []
    for name, _, _, log in TERM_ASSETS:
        if name not in data:
            st.markdown(f"<div class='note'>{name} 데이터를 받지 못했어요.</div>", unsafe_allow_html=True)
            continue
        paths = term_paths(data[name])
        nows = {"1기": now_p, "2기": now_p}
        title = name
        if view == "고점 맞춤" and "1기" in paths and "2기" in paths:
            sh = peak_shift(paths, now_p)
            paths["2기"] = paths["2기"].assign(진행률=paths["2기"]["진행률"] + sh)
            nows = {"1기": now_p + sh, "2기": now_p + sh}
            title = f"{name} (2기 {sh:+.0f} 지점 이동)"
        if "1기" not in paths or "2기" not in paths:
            st.markdown(f"<div class='note'>{name}: 데이터가 부족해요.</div>", unsafe_allow_html=True)
            sums.append(term_summary(name, paths, nows))
            continue
        st.markdown(f"<div style='text-align:center;font-weight:800;font-size:1rem;margin-top:10px'>{title}</div>"
                    f"<div class='note' style='margin:2px 0 -4px'><span style='color:#9C978C'>━</span> 1기(전체) &nbsp; "
                    f"<span style='color:{T['accent']}'>━</span> 2기(오늘까지)</div>", unsafe_allow_html=True)
        st.altair_chart(term_chart(title, paths, nows, log, shape), width="stretch")
        sums.append(term_summary(name, paths, nows))
    if sums:
        st.markdown("<div class='cardx why'><b style='font-size:1rem'>비슷하게 흘러가나?</b><br>" + "<br>".join(f"· {x}" for x in sums) + "</div>",
                    unsafe_allow_html=True)
    st.markdown("<div class='note'>지수·코인은 가격 기준, SCHD는 가격과 배당 재투자 기준 둘 다. 닮은 정도는 두 선의 모양이 얼마나 같이 움직였는지(1에 가까울수록 닮음). "
                f"출처: {', '.join(sorted(set(src.values()))) or '-'}</div>", unsafe_allow_html=True)
