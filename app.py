"""주식 예측 노트 (Streamlit)

종목 하나를 골라 1주/1개월 뒤 방향을 앱과 내가 각각 예측하고, 기간이 지나면 자동으로 채점해
왜 맞았는지·틀렸는지 보여 준다. 화면은 탭 3개: 예측하기 / 결과 확인 / 내 성적.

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

st.set_page_config(page_title="주식 예측 노트", page_icon="📊", layout="centered")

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
.block-container {{ padding-top: 2.2rem; max-width: 760px; }}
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
.note {{ font-size:.82rem; color:{T['ink3']}; text-align:center; margin-top:4px; }}
.why b {{ color:{T['ink']}; }}
.why {{ color:{T['ink2']}; font-size:.93rem; line-height:1.65; }}
.why a {{ color:{T['accent_d']}; text-decoration:none; }}
div[data-testid="stTabs"] button p {{ font-weight:700; font-size:1rem; }}
.st-key-up button, .st-key-down button {{ height:52px; font-size:1.05rem; font-weight:800; border-radius:12px; }}
.st-key-up button {{ background:{T['sage_l']}; color:{T['sage']}; border:none; }}
.st-key-down button {{ background:{T['accent_l']}; color:{T['accent_d']}; border:none; }}
@media (max-width:640px) {{
  .block-container {{ padding-left:.9rem; padding-right:.9rem; padding-top:1.2rem; }}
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
    page_header("주식 예측 노트", "로그인", "lock")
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
@st.cache_data(ttl=60 * 60 * 6, show_spinner="기록 불러오는 중... (처음엔 30초쯤 걸려요)")
def load_real() -> pd.DataFrame:
    import yfinance as yf

    px = yf.download(ALL + list(INDEX.values()), period="10y", auto_adjust=True, progress=False, threads=True)["Close"]
    px = px.dropna(axis=1, how="all").dropna(how="all")
    if px.shape[1] < 40 or len(px) < 500:
        raise RuntimeError("받아온 기록이 너무 적어요.")
    return px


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
AVAIL = [t for t in ALL if t in prices.columns]


def series(t: str) -> pd.Series:
    return prices[t].dropna()


# ------------------------------------------------------------------ 지표
# 각 지표: (키, 이름, 설명 함수). 값은 그날까지의 기록만으로 계산한다.
FEATS = ["r1m", "r3m", "mom", "ma200", "rsi", "dd", "vol", "m1m", "mma200"]
FEAT_NAME = {
    "r1m": "1개월 수익률", "r3m": "3개월 수익률", "mom": "1년 모멘텀", "ma200": "200일 이동평균선",
    "rsi": "RSI(과열·침체)", "dd": "52주 고점 대비", "vol": "변동성", "m1m": "지수 1개월 수익률",
    "mma200": "지수 200일선",
}


def rsi(s: pd.Series, n: int = 14) -> pd.Series:
    d = s.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


def feats_frame(s: pd.Series, m: pd.Series) -> pd.DataFrame:
    m = m.reindex(s.index).ffill()
    f = pd.DataFrame(index=s.index)
    f["r1m"] = s.pct_change(21)
    f["r3m"] = s.pct_change(63)
    f["mom"] = s.shift(21).pct_change(231)
    f["ma200"] = s / s.rolling(200).mean() - 1
    f["rsi"] = rsi(s)
    f["dd"] = s / s.rolling(252).max() - 1
    f["vol"] = s.pct_change().rolling(20).std() * np.sqrt(252)
    f["m1m"] = m.pct_change(21)
    f["mma200"] = m / m.rolling(200).mean() - 1
    return f


@st.cache_data(show_spinner="지난 10년 기록으로 예측 방법을 맞추는 중...")
def fit_model(px: pd.DataFrame, market: str, days: int, until: str):
    """그 시장 종목들의 지난 기록(until 이전에 결과가 나온 것만)으로 '오를 확률' 로지스틱 회귀를 맞춘다."""
    cut = pd.Timestamp(until)
    m = px[INDEX[market]].dropna()
    X, y = [], []
    for t in [t for t in AVAIL if (mkt(t) == market)]:
        s = px[t].dropna()
        f = feats_frame(s, m)
        fut = s.shift(-days) / s - 1
        d = f.assign(y=(fut > 0).astype(float), fut=fut).dropna()
        d = d[d.index <= cut - pd.tseries.offsets.BDay(days)].iloc[::5]  # 주 1번 간격으로 표본
        X.append(d[FEATS].to_numpy())
        y.append(d["y"].to_numpy())
    X, y = np.vstack(X), np.concatenate(y)
    mu, sd = X.mean(0), X.std(0) + 1e-9
    Z = np.column_stack([np.ones(len(X)), (X - mu) / sd])
    w = np.zeros(Z.shape[1])
    lam = 2.0  # 과하게 맞추지 않도록 살짝 눌러 준다
    for _ in range(25):  # 뉴턴법
        p = 1 / (1 + np.exp(-Z @ w))
        g = Z.T @ (p - y) + lam * np.r_[0, w[1:]]
        H = (Z * (p * (1 - p))[:, None]).T @ Z + lam * np.diag(np.r_[0, np.ones(len(w) - 1)])
        w -= np.linalg.solve(H, g)
    return {"w": w.tolist(), "mu": mu.tolist(), "sd": sd.tolist(), "base": float(y.mean()), "n": int(len(y))}


def predict(t: str, period: str, day=None):
    """종목 t의 day(기본: 최신) 기준 지표와 '오를 확률'."""
    days = PERIODS[period]["days"]
    s = series(t)
    m = prices[INDEX[mkt(t)]].dropna()
    f = feats_frame(s, m)
    if day is not None:
        f = f.loc[: pd.Timestamp(day)]
    row = f.iloc[-1]
    model = fit_model(prices, mkt(t), days, str(prices.index[-1].date()))
    w, mu, sd = np.array(model["w"]), np.array(model["mu"]), np.array(model["sd"])
    x = row[FEATS].to_numpy(dtype=float)
    z = (x - mu) / sd
    contrib = w[1:] * z
    prob = float(1 / (1 + np.exp(-(w[0] + contrib.sum())))) if np.isfinite(z).all() else model["base"]
    snap = {k: (None if not np.isfinite(v) else round(float(v), 4)) for k, v in zip(FEATS, x)}
    dirs = {k: (0 if not np.isfinite(c) or abs(c) < 0.02 else int(np.sign(c))) for k, c in zip(FEATS, contrib)}
    return {"prob": prob, "base": model["base"], "snap": snap, "dirs": dirs, "day": f.index[-1]}


def pct(x: float, plus=True) -> str:
    return f"{x * 100:+.1f}%".replace("-0.0%", "0.0%") if plus else f"{x * 100:.0f}%"


def advice(t: str, p: dict) -> list:
    v = p["snap"]
    out = []
    if v["r3m"] is not None and v["ma200"] is not None:
        good = v["ma200"] > 0
        out.append(("trending_up" if good else "trending_down",
                    f"3개월 수익률 {pct(v['r3m'])}, 주가가 200일 이동평균선보다 {'위' if good else '아래'}에 있어요. "
                    + ("상승 추세예요." if good and v["r3m"] > 0 else "하락 추세예요." if not good else "장기 추세는 괜찮지만 최근은 주춤해요.")))
    if v["rsi"] is not None:
        r = v["rsi"]
        if r >= 70:
            msg = f"RSI {r:.0f}, 과매수 구간이에요. 단기 조정이 올 수 있어요."
        elif r <= 30:
            msg = f"RSI {r:.0f}, 과매도 구간이에요. 반등이 나올 수 있어요."
        else:
            msg = f"RSI {r:.0f}, 과열도 침체도 아닌 보통 구간이에요."
        dd = v["dd"]
        if dd is not None:
            msg += f" 52주 고점보다 {abs(dd) * 100:.0f}% 아래예요." if dd < -0.02 else " 52주 고점 근처예요."
        out.append(("speed", msg))
    if v["m1m"] is not None and v["mma200"] is not None:
        good = v["mma200"] > 0
        out.append(("public", f"{INDEX_NAME[mkt(t)]} 지수는 1개월 {pct(v['m1m'])}, 시장 분위기는 "
                    + ("좋아요." if good and v["m1m"] > 0 else "엇갈려요." if good or v["m1m"] > 0 else "약세예요.")))
    return out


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


# ------------------------------------------------------------------ 기록 저장 (구글 시트, 없으면 이 기기 파일)
TAB = "notes"
COLS = ["번호", "기록시각", "기준일", "종목코드", "이름", "기간", "마감일", "시작값", "내예측", "앱예측", "앱확률", "보통확률", "메모", "지표"]
LOCAL = "notes_local.csv"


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
        ws = sh.add_worksheet(TAB, rows=2000, cols=len(COLS))
    if ws.row_values(1) != COLS:
        ws.update([COLS], "A1")
    return ws


@st.cache_data(ttl=120, show_spinner=False)
def load_notes() -> pd.DataFrame:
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


def save_note(row: list) -> str | None:
    try:
        ws = get_ws()
    except Exception as e:  # noqa: BLE001
        return f"저장하지 못했어요: {e}"
    if ws is not None:
        try:
            ws.append_row(row, value_input_option="RAW")
        except Exception as e:  # noqa: BLE001
            return f"저장하지 못했어요: {e}"
    else:
        df = load_notes()
        pd.concat([df, pd.DataFrame([row], columns=COLS)]).to_csv(LOCAL, index=False)
    load_notes.clear()
    return None


# ------------------------------------------------------------------ 채점
def close_on(t: str, day) -> tuple:
    s = series(t).loc[: pd.Timestamp(day)]
    return (s.index[-1], float(s.iloc[-1])) if len(s) else (None, np.nan)


def grade(r: pd.Series) -> dict:
    t, start, due = r["종목코드"], pd.Timestamp(r["기준일"]), pd.Timestamp(r["마감일"])
    last = series(t).index[-1]
    s0 = float(r["시작값"])
    d1, s1 = close_on(t, min(due, last))
    chg = s1 / s0 - 1
    out = {"done": due <= last, "chg": chg, "now_day": d1, "left": max((due - last).days, 0)}
    if out["done"]:
        actual = "오름" if chg > 0 else "내림"
        idx = INDEX[mkt(t)]
        m0, m1 = close_on(idx, start)[1], close_on(idx, due)[1]
        out.update(actual=actual, mine=r["내예측"] == actual, app=r["앱예측"] == actual, mchg=m1 / m0 - 1)
    return out


def why(r: pd.Series, g: dict) -> list:
    """왜 맞았나/틀렸나: 시장 vs 종목, 지표 성적표, 결정적인 날과 뉴스."""
    t = r["종목코드"]
    name = INFO[t]["name"]
    lines = []
    # 1) 시장 vs 종목
    own = g["chg"] - g["mchg"]
    if abs(g["chg"]) < 0.005:
        lines.append(f"거의 그대로였어요({pct(g['chg'])}). 방향을 맞히기 어려운 기간이었어요.")
    elif np.sign(own) == np.sign(g["chg"]) and abs(own) > abs(g["mchg"]):
        lines.append(f"{INDEX_NAME[mkt(t)]} 지수 {pct(g['mchg'])}, {name} {pct(g['chg'])}. 시장보다 <b>종목 자체의 힘</b>이 컸어요.")
    else:
        lines.append(f"{INDEX_NAME[mkt(t)]} 지수 {pct(g['mchg'])}, {name} {pct(g['chg'])}. 대부분 <b>시장(지수) 흐름</b>을 따라갔어요.")
    # 2) 지표 성적표
    try:
        dirs = json.loads(r["지표"]).get("dirs", {})
    except Exception:  # noqa: BLE001
        dirs = {}
    sign = 1 if g["actual"] == "오름" else -1
    right = [FEAT_NAME[k] for k, d in dirs.items() if d == sign]
    wrong = [FEAT_NAME[k] for k, d in dirs.items() if d == -sign]
    if right or wrong:
        lines.append(f"그때 지표 중 맞은 쪽: <b>{', '.join(right) or '없음'}</b> · 틀린 쪽: {', '.join(wrong) or '없음'}")
    # 3) 결정적인 날
    s = series(t)
    seg = s.loc[pd.Timestamp(r["기준일"]): pd.Timestamp(r["마감일"])].pct_change().dropna()
    if len(seg):
        top = seg.abs().nlargest(2).index
        e = earnings_dates(t)
        for d in sorted(top):
            txt = f"<b>{d:%m월 %d일}</b> 하루 {pct(seg[d])}"
            if len(e) and ((e["date"] - d).abs() <= pd.Timedelta(days=2)).any():
                hit = e.loc[(e["date"] - d).abs().idxmin()]
                sp = hit.get("Surprise(%)")
                txt += " · 실적 발표" + (f"(예상보다 {'좋음' if sp > 0 else '나쁨'} {sp:+.1f}%)" if pd.notna(sp) else "")
            heads = news(name, str((d - pd.Timedelta(days=2)).date()), str((d + pd.Timedelta(days=2)).date()), 2)
            if heads:
                txt += "<br>" + "<br>".join(f"· <a href='{l}' target='_blank'>{h.replace('<', '&lt;')}</a>" for h, l in heads)
            lines.append(txt)
    return lines


# ------------------------------------------------------------------ 시장 지도 (히트맵)
MAP_SPAN = {"오늘": 1, "1주": 5, "1개월": 21}


def label_of(t: str) -> str:
    return f"{INFO[t]['name']} ({t}) · {INFO[t]['intro']}"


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


def heatmap(span: str):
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
    labels = [i[4:] for i in ids[: len(ids) - len(rows)]] + [INFO[r[0]]["name"] for r in rows]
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


# ------------------------------------------------------------------ 화면
if demo:
    st.warning("실제 기록을 불러오지 못해서 무작위 연습용 데이터를 보여 주고 있어요.")

tab1, tab2, tab3 = st.tabs([":material/edit_note: 예측하기", ":material/fact_check: 결과 확인", ":material/insights: 내 성적"])

with tab1:
    page_header("예측하기", "시장 지도", "grid_view")
    span = st.segmented_control("지도 기간", list(MAP_SPAN), default="오늘", label_visibility="collapsed",
                                width="stretch", key="span") or "오늘"
    mk = f"map_{span}_{st.session_state.get('map_n', 0)}"
    ev = st.plotly_chart(heatmap(span), key=mk, on_select="rerun", selection_mode="points",
                         config={"displayModeBar": False, "scrollZoom": False}, width="stretch")
    pts = ev.get("selection", {}).get("points", []) if ev else []
    if pts:  # 누른 칸으로 종목을 바꾸고, 확대된 지도는 처음 모습으로 되돌린다
        hit = next((x.get("id") for x in pts if x.get("id") in INFO), None)
        if hit:
            st.session_state["pick"] = label_of(hit)
        st.session_state["map_n"] = st.session_state.get("map_n", 0) + 1
        st.rerun()
    st.markdown("<div class='note' style='margin:-6px 0 12px'>칸 크기 = 시가총액(ETF는 운용자산), 색 = 등락률. 칸을 누르면 아래에서 예측할 수 있어요.</div>",
                unsafe_allow_html=True)

    names = {label_of(t): t for t in AVAIL}
    if st.session_state.get("pick") not in names:
        st.session_state["pick"] = label_of("NVDA" if "NVDA" in AVAIL else AVAIL[0])
    pick = st.selectbox("종목", list(names), key="pick", label_visibility="collapsed")
    t = names[pick]
    period = st.segmented_control("기간", list(PERIODS), default="1개월", label_visibility="collapsed", width="stretch") or "1개월"
    p = predict(t, period)

    s = series(t).iloc[-252:]
    df = s.rename("주가").reset_index()
    df.columns = ["날짜", "주가"]
    ch = (
        alt.Chart(df)
        .mark_line(color=T["accent"], strokeWidth=2.2)
        .encode(x=alt.X("날짜:T", title=None, axis=alt.Axis(format="%y.%m", grid=False)),
                y=alt.Y("주가:Q", title=None, scale=alt.Scale(zero=False)),
                tooltip=[alt.Tooltip("날짜:T", format="%Y-%m-%d"), alt.Tooltip("주가:Q", format=",.0f")])
        .properties(height=210)
        .configure_view(strokeWidth=0)
    )
    st.altair_chart(ch, width="stretch")

    up = p["prob"] >= 0.5
    st.markdown(
        f"<div class='duo'><div class='cardx big'><div class='lab'>앱 예측 · {period} 뒤</div>"
        f"<div class='num' style='color:{T['sage'] if up else T['accent_d']}'>{'상승' if up else '하락'}</div>"
        f"<div class='sub'>상승 확률 {pct(p['prob'], False)}</div></div>"
        f"<div class='cardx big'><div class='lab'>평소 상승 확률</div><div class='num' style='color:{T['ink2']}'>{pct(p['base'], False)}</div>"
        f"<div class='sub'>지난 10년, 아무 날이나 {period} 보유 시</div></div></div>", unsafe_allow_html=True)

    tips = advice(t, p)
    e = earnings_dates(t)
    due = (p["day"] + PERIODS[period]["offset"]).normalize()
    if len(e):
        nxt = e[(e["date"] > p["day"]) & (e["date"] <= due)]
        if len(nxt):
            tips.append(("event", f"기간 안에 실적 발표가 있어요({nxt['date'].min():%m월 %d일}). 주가가 크게 움직일 수 있어요."))
    st.markdown("<div class='cardx'>" + "".join(f"<div class='tip'>{ms(i)}<div>{m}</div></div>" for i, m in tips) + "</div>",
                unsafe_allow_html=True)

    st.markdown(f"<div style='text-align:center;font-weight:800;margin:14px 0 6px'>내 생각은? <span style='color:{T['ink3']};font-weight:600'>· 마감 {due:%Y-%m-%d}</span></div>", unsafe_allow_html=True)
    memo = st.text_input("메모", placeholder="한 줄 이유 (선택)", label_visibility="collapsed")
    choice = None
    with st.container(horizontal=True, key="pickrow"):
        if st.button("▲ 상승", key="up", width="stretch"):
            choice = "오름"
        if st.button("▼ 하락", key="down", width="stretch"):
            choice = "내림"
    if choice:
        notes = load_notes()
        dup = notes[(notes["종목코드"] == t) & (notes["기간"] == period) & (notes["기준일"].astype(str) == str(p["day"].date()))]
        if len(dup):
            st.info("같은 날 같은 종목·기간 예측이 이미 있어요. 결과 확인 탭에서 볼 수 있어요.")
        else:
            row = [
                int(len(notes) + 1), pd.Timestamp.now(tz="Asia/Seoul").strftime("%Y-%m-%d %H:%M"), str(p["day"].date()),
                t, INFO[t]["name"], period, str(due.date()), round(float(series(t).loc[: p["day"]].iloc[-1]), 4),
                choice, "오름" if up else "내림", round(p["prob"], 3), round(p["base"], 3), memo,
                json.dumps({"snap": p["snap"], "dirs": p["dirs"]}, ensure_ascii=False),
            ]
            err = save_note(row)
            if err:
                st.error(err)
            else:
                st.success(f"저장했어요. {due:%m월 %d일}에 결과 확인 탭에서 채점돼요.")
    st.markdown("<div class='note'>투자 권유가 아니에요. 실제 돈을 넣기 전에 기록을 충분히 쌓아 확인하세요.</div>", unsafe_allow_html=True)

notes = load_notes()
graded = []
for _, r in notes.iterrows():
    try:
        graded.append((r, grade(r)))
    except Exception:  # noqa: BLE001
        continue

with tab2:
    page_header("결과 확인", "기록", "fact_check")
    if not graded:
        st.markdown("<div class='cardx' style='text-align:center;color:#55514A'>아직 예측이 없어요. 예측하기 탭에서 첫 예측을 남겨 보세요.</div>", unsafe_allow_html=True)
    for r, g in sorted(graded, key=lambda x: str(x[0]["기준일"]), reverse=True):
        if g["done"]:
            badge = ":green-badge[맞음]" if g["mine"] else ":orange-badge[틀림]"
        else:
            badge = f":gray-badge[D-{g['left']}]"
        updown = lambda v: "상승" if v == "오름" else "하락"
        label = f"{badge} **{r['이름']}** · {r['기간']} · {pct(g['chg'])}"
        with st.expander(label):
            meta = (f"<div class='meta2'>{r['기준일']} → {r['마감일']} · 내 예측 <b>{updown(r['내예측'])}</b> · 앱 예측 {updown(r['앱예측'])}"
                    f" · {'결과' if g['done'] else '지금까지'} {pct(g['chg'])}</div>")
            if not g["done"]:
                st.markdown(meta + f"<div class='why'>마감까지 {g['left']}일 남았어요.</div>", unsafe_allow_html=True)
                continue
            head = (f"실제로 <b>{updown(g['actual'])}</b>했어요. 나는 {'맞혔고' if g['mine'] else '틀렸고'}, "
                    f"앱은 {'맞혔어요' if g['app'] else '틀렸어요'}.")
            if str(r.get("메모", "") or "").strip() and str(r.get("메모")) != "nan":
                head += f"<br>그때 내 이유: “{str(r['메모']).replace('<', '&lt;')}”"
            st.markdown(meta + "<div class='why'>" + "<br><br>".join([head] + why(r, g)) + "</div>", unsafe_allow_html=True)

with tab3:
    page_header("내 성적", "기록", "insights")
    done = [(r, g) for r, g in graded if g["done"]]
    n = len(done)
    mine = sum(g["mine"] for _, g in done)
    app = sum(g["app"] for _, g in done)
    allup = sum(g["actual"] == "오름" for _, g in done)
    cells = []
    for lab, k, sub, color in [
        ("내 적중률", mine, "내가 맞힌 비율", T["accent"]),
        ("앱 적중률", app, "같은 건에서 앱", T["ink2"]),
        ("무조건 상승", allup, "이걸 넘어야 실력", T["ink2"]),
    ]:
        val = f"{k / n * 100:.0f}%" if n else "–"
        cells.append(f"<div class='cardx big'><div class='lab'>{lab}</div><div class='num' style='color:{color}'>{val}</div>"
                     f"<div class='sub'>{k}/{n}건<br>{sub}</div></div>")
    st.markdown("<div class='trio'>" + "".join(cells) + "</div>", unsafe_allow_html=True)
    if n < 20:
        st.markdown(f"<div class='note'>채점된 기록 {n}건. 20건은 넘어야 운인지 실력인지 조금씩 보여요.</div>", unsafe_allow_html=True)
    else:
        from math import comb

        p_luck = sum(comb(n, k) for k in range(mine, n + 1)) / 2**n
        st.markdown(f"<div class='note'>동전 던지기로 이만큼 맞힐 확률 {p_luck * 100:.1f}%. 낮을수록 운이 아닐 가능성이 커요.</div>", unsafe_allow_html=True)
    st.markdown("<div class='note'>투자 권유가 아니에요. 실제 돈을 넣기 전에 기록을 충분히 쌓아 확인하세요.</div>", unsafe_allow_html=True)
