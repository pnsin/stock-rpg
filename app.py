"""캐릭터 성장기 대시보드 (Streamlit)

캐릭터 50명의 지난 기록(차트)을 성장기로 보고, 지금 1년 흐름과 닮은 다른 캐릭터들의
과거 구간이 그다음 1·2달 동안 어떻게 컸는지로 앞으로 잘 클 캐릭터를 추린다.

실행:  streamlit run app.py
"""
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="대시보드", page_icon="📊", layout="centered")


# ------------------------------------------------------------------ 비밀번호
def check_password() -> bool:
    """공개 저장소이므로 비밀번호는 코드에 쓰지 않고 st.secrets["APP_PASSWORD"]에서 읽는다."""
    import hmac

    try:
        expected = st.secrets["APP_PASSWORD"]
    except Exception:  # noqa: BLE001
        st.error(
            "APP_PASSWORD가 설정되지 않아 앱을 잠가 두었어요.\n\n"
            "Streamlit Cloud: 앱 Settings → Secrets 에 `APP_PASSWORD = \"원하는비밀번호\"` 추가\n\n"
            "내 컴퓨터: `.streamlit/secrets.toml` 파일에 같은 줄 추가"
        )
        return False
    if st.session_state.get("authed"):
        return True
    pw = st.text_input("🔒 비밀번호", type="password")
    if pw:
        if hmac.compare_digest(pw, str(expected)):
            st.session_state["authed"] = True
            st.rerun()
        else:
            st.error("비밀번호가 틀렸어요.")
    return False


if not check_password():
    st.stop()


# ------------------------------------------------------------------ 캐릭터 50명
# 클래스 = 캐릭터가 하는 일(업종). 같은 일을 하는 캐릭터들은 같은 바람을 맞아 함께 크거나 함께 주춤하는 일이 많다.
CLASSES = {
    "IT": ("🧙 마법사", "기술 (반도체, 소프트웨어)", "보이지 않는 것으로 세상을 바꿔요"),
    "HC": ("✝️ 성직자", "의료, 제약", "사람을 치료해요"),
    "FIN": ("💰 상인", "금융 (은행, 카드, 보험)", "돈을 굴려요"),
    "EN": ("⚔️ 전사", "에너지 (석유, 가스)", "힘이 세지만 유가라는 날씨에 크게 흔들려요"),
    "IND": ("🛡️ 기사", "산업 (항공, 기계, 운송)", "나라의 기반을 지켜요"),
    "CD": ("🎻 음유시인", "여가·소비 (자동차, 쇼핑, 외식)", "사람들의 즐거움을 팔아요"),
    "CS": ("🌾 농부", "생활필수품 (식품, 생활용품)", "언제나 필요한 것을 꾸준히 만들어요"),
    "COM": ("📡 소환사", "통신, 미디어", "멀리 있는 것을 불러와요"),
    "UT": ("⚗️ 연금술사", "전기, 가스 공급", "에너지를 바꿔서 나눠 줘요"),
    "MAT": ("🔨 대장장이", "소재 (화학, 금속)", "다른 캐릭터가 쓸 재료를 만들어요"),
}

CHARS = [
    ("AAPL", "애플", "아이폰·맥을 만드는 회사", "IT"),
    ("MSFT", "마이크로소프트", "윈도우·오피스·클라우드", "IT"),
    ("NVDA", "엔비디아", "AI용 그래픽 칩", "IT"),
    ("AMZN", "아마존", "온라인 쇼핑·클라우드", "CD"),
    ("GOOGL", "알파벳(구글)", "검색·유튜브", "COM"),
    ("META", "메타", "페이스북·인스타그램", "COM"),
    ("AVGO", "브로드컴", "통신·네트워크 칩", "IT"),
    ("TSLA", "테슬라", "전기차", "CD"),
    ("BRK-B", "버크셔 해서웨이", "워런 버핏이 이끄는 지주회사", "FIN"),
    ("JPM", "JP모건", "미국 최대 은행", "FIN"),
    ("LLY", "일라이 릴리", "비만·당뇨 치료제", "HC"),
    ("V", "비자", "카드 결제망", "FIN"),
    ("WMT", "월마트", "대형 할인마트", "CS"),
    ("XOM", "엑슨모빌", "석유·가스", "EN"),
    ("UNH", "유나이티드헬스", "건강보험·의료 서비스", "HC"),
    ("MA", "마스터카드", "카드 결제망", "FIN"),
    ("ORCL", "오라클", "데이터베이스·클라우드", "IT"),
    ("COST", "코스트코", "회원제 창고형 마트", "CS"),
    ("HD", "홈디포", "집수리·인테리어 용품점", "CD"),
    ("PG", "P&G", "세제·면도기·기저귀", "CS"),
    ("JNJ", "존슨앤드존슨", "의약품·의료기기", "HC"),
    ("NFLX", "넷플릭스", "영상 스트리밍", "COM"),
    ("BAC", "뱅크오브아메리카", "대형 은행", "FIN"),
    ("ABBV", "애브비", "면역질환 치료제", "HC"),
    ("CRM", "세일즈포스", "기업용 고객관리 소프트웨어", "IT"),
    ("KO", "코카콜라", "음료", "CS"),
    ("CVX", "셰브론", "석유·가스", "EN"),
    ("MRK", "머크", "의약품·백신", "HC"),
    ("AMD", "AMD", "컴퓨터·서버용 칩", "IT"),
    ("PEP", "펩시코", "음료·과자", "CS"),
    ("CSCO", "시스코", "인터넷 네트워크 장비", "IT"),
    ("TMO", "써모피셔", "실험·연구 장비", "HC"),
    ("ADBE", "어도비", "포토샵·PDF", "IT"),
    ("WFC", "웰스파고", "대형 은행", "FIN"),
    ("MCD", "맥도날드", "햄버거 프랜차이즈", "CD"),
    ("ACN", "액센츄어", "IT 컨설팅", "IT"),
    ("LIN", "린데", "산업용 가스", "MAT"),
    ("IBM", "IBM", "기업용 IT 서비스", "IT"),
    ("ABT", "애보트", "의료·진단 기기", "HC"),
    ("GE", "GE 에어로스페이스", "항공기 엔진", "IND"),
    ("DIS", "디즈니", "영화·테마파크", "COM"),
    ("QCOM", "퀄컴", "스마트폰 칩", "IT"),
    ("CAT", "캐터필러", "건설·광산 장비", "IND"),
    ("TXN", "텍사스 인스트루먼트", "전자기기용 칩", "IT"),
    ("INTU", "인튜이트", "세금·회계 소프트웨어", "IT"),
    ("AMGN", "암젠", "바이오 의약품", "HC"),
    ("PM", "필립모리스", "담배", "CS"),
    ("GS", "골드만삭스", "투자은행", "FIN"),
    ("ISRG", "인튜이티브 서지컬", "수술 로봇", "HC"),
    ("NEE", "넥스트에라 에너지", "전기·재생에너지", "UT"),
]
INFO = {t: {"name": n, "intro": i, "cls": c} for t, n, i, c in CHARS}
ALL_TICKERS = [c[0] for c in CHARS]
K = 10  # 닮은꼴 몇 명을 볼지
TOPN = 10  # 유망주 명단 인원



def label(t: str) -> str:
    return f"{INFO[t]['name']} ({t})"


def cls_name(t: str) -> str:
    return CLASSES[INFO[t]["cls"]][0]


def class_guide():
    with st.expander("클래스는 왜 나뉘었나요?"):
        st.markdown(
            "클래스는 캐릭터가 **어떤 일을 하는지**로 나눈 거예요. 같은 일을 하는 캐릭터들은 같은 바람을 맞아서 "
            "함께 크거나 함께 주춤하는 일이 많아요. 그래서 클래스를 보면 이 캐릭터가 혼자 잘 큰 건지, "
            "클래스 전체가 잘 큰 건지 구분할 수 있어요."
        )
        used = sorted({INFO[t]["cls"] for t in ALL_TICKERS}, key=list(CLASSES).index)
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "클래스": CLASSES[c][0],
                        "하는 일": CLASSES[c][1],
                        "설명": CLASSES[c][2],
                        "인원": sum(INFO[t]["cls"] == c for t in ALL_TICKERS),
                    }
                    for c in used
                ]
            ),
            hide_index=True,
            width="stretch",
        )


# ------------------------------------------------------------------ 데이터
@st.cache_data(ttl=60 * 60 * 12, show_spinner="기록 불러오는 중... (처음엔 30초쯤 걸려요)")
def load_real() -> pd.DataFrame:
    import yfinance as yf

    px = yf.download(ALL_TICKERS, period="10y", auto_adjust=True, progress=False, threads=True)["Close"]
    px = px.dropna(axis=1, how="all").ffill().dropna(how="all")
    px = px[[t for t in ALL_TICKERS if t in px.columns]]
    if px.shape[1] < 40 or len(px) < 500:
        raise RuntimeError("받아온 기록이 너무 적어요.")
    return px


@st.cache_data
def load_demo() -> pd.DataFrame:
    rng = np.random.default_rng(7)
    days = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=252 * 10)
    n = len(ALL_TICKERS)
    drift = rng.normal(0.0004, 0.0003, n)
    vol = rng.uniform(0.01, 0.025, n)
    market = rng.normal(0, 0.007, len(days))[:, None]
    r = drift + market + rng.normal(0, 1, (len(days), n)) * vol
    return pd.DataFrame(100 * np.exp(np.cumsum(r, axis=0)), index=days, columns=ALL_TICKERS)



# ------------------------------------------------------------------ 닮은꼴 엔진
# 세 가지 '기간'을 같은 방법으로 계산한다.
#   다음 주   : 주 단위 기록, 1년 = 52주, 1주 뒤를 예측
#   1·2개월 뒤 : 달 단위 기록, 1년 = 12달, 1·2달 뒤를 예측
PERIODS = {
    "다음 주": {"freq": "W-FRI", "win": 52, "h": 1, "unit": "주", "offset": pd.DateOffset(weeks=1)},
    "1개월 뒤": {"freq": "ME", "win": 12, "h": 1, "unit": "달", "offset": pd.DateOffset(months=1)},
    "2개월 뒤": {"freq": "ME", "win": 12, "h": 2, "unit": "달", "offset": pd.DateOffset(months=2)},
}


@st.cache_data(show_spinner="닮은꼴 계산 준비 중...")
def build_engine(px: pd.DataFrame, freq: str, win: int, horizons: tuple):
    """기간마다 '평균(중앙값) 대비 성장'을 만들고, 모든 캐릭터의 모든 1년 구간을 미리 잘라 둔다."""
    bars = px.resample(freq).last()
    ret = bars.pct_change()
    ex = ret.sub(ret.median(axis=1), axis=0)  # 0보다 크면 그 기간에 평균보다 잘 큼
    R = ex.to_numpy()
    T, N = R.shape
    W = np.full((T, N, win), np.nan)  # W[e, j] = 캐릭터 j의 e시점까지 1년 누적 곡선
    for e in range(win, T):
        W[e] = np.cumsum(R[e - win + 1 : e + 1], axis=0).T
    partial = bool(px.index[-1] + pd.offsets.BDay(1) <= bars.index[-1])  # 마지막 기간이 아직 진행 중
    F = {}
    for h in horizons:
        f = np.full((T, N), np.nan)
        for s in range(1, h + 1):
            f[: T - h] = np.nan_to_num(f[: T - h]) + R[s : T - h + s]
        if partial:  # 아직 안 끝난 기간은 '정답'으로 쓰지 않는다
            f[max(T - 1 - h, 0) : T - 1] = np.nan
        F[h] = f
    return bars.index, R, W, F, partial


def analogs_all(W, F, t: int, h: int, k: int = K):
    """t시점 모든 캐릭터에 대해, 1년 곡선이 가장 닮은 '다른 캐릭터'의 과거 1년 구간을 캐릭터당 하나씩 k개 찾는다.
    그 구간 뒤 h기간의 결과가 t시점에 이미 알려져 있어야 한다 (미래를 훔쳐보지 않기).
    돌려주는 값: 캐릭터 i -> [(구간 끝 시점, 닮은꼴 캐릭터, 거리, 그다음 h기간 평균 대비 성장), ...]"""
    T, N, L = W.shape
    last_e = t - h
    out = {i: [] for i in range(N)}
    if last_e < L:
        return out
    C = W[L : last_e + 1]
    E = C.shape[0]
    Cf = C.reshape(E * N, L)
    valid = ~np.isnan(Cf).any(axis=1) & ~np.isnan(F[L : last_e + 1].reshape(-1))
    Q = W[t]
    qvalid = ~np.isnan(Q).any(axis=1)
    C0 = np.where(valid[:, None], Cf, 0.0)
    Q0 = np.nan_to_num(Q)
    D2 = (C0**2).sum(1)[:, None] + (Q0**2).sum(1)[None, :] - 2 * C0 @ Q0.T  # (E*N, N)
    D2[~valid] = np.inf
    D2 = D2.reshape(E, N, N)  # [구간 끝, 닮은꼴 캐릭터, 기준 캐릭터]
    D2[:, np.arange(N), np.arange(N)] = np.inf  # 자기 자신은 제외
    be = D2.argmin(axis=0)
    bd = np.take_along_axis(D2, be[None], axis=0)[0]
    order = np.argsort(bd, axis=0)[:k]
    for i in range(N):
        if not qvalid[i]:
            continue
        for j in order[:, i]:
            if np.isinf(bd[j, i]):
                break
            e = int(be[j, i]) + L
            out[i].append((e, int(j), float(np.sqrt(max(bd[j, i], 0))), float(F[e, j])))
    return out


def scores_at(R, W, F, t: int, h: int) -> pd.DataFrame:
    L = W.shape[2]
    an = analogs_all(W, F, t, h)
    prob = np.array([np.mean([a[3] > 0 for a in an[i]]) if an[i] else np.nan for i in range(R.shape[1])])
    mom = np.sum(R[t - L + 1 : t], axis=0)  # 지난 1년(마지막 한 칸 제외) 동안 평균보다 얼마나 잘 컸나
    rev = -R[t]  # 바로 직전에 반짝 오른 캐릭터는 감점
    df = pd.DataFrame({"닮은꼴": prob, "기세": mom, "반등주의": rev})
    rk = df.rank(pct=True)
    df["종합"] = 0.5 * rk["닮은꼴"] + 0.3 * rk["기세"] + 0.2 * rk["반등주의"]
    return df


@st.cache_data(show_spinner="과거에 같은 방법을 돌려 보는 중... (하루에 한 번만 오래 걸려요)")
def run_history(px: pd.DataFrame, period: str):
    """과거 매 시점마다 그때 기록만으로 명단을 뽑고, 실제 결과와 맞춰 본다."""
    p = PERIODS[period]
    idx, R, W, F, _ = build_engine(px, p["freq"], p["win"], (p["h"],))
    f = F[p["h"]]
    T = len(idx)
    start = p["win"] * 2 if p["freq"] == "ME" else max(p["win"] * 2, T - 156)  # 주 단위는 최근 3년만
    scores, rows = {}, []
    for t in range(start, T):
        s = scores_at(R, W, f, t, p["h"])
        scores[t] = s
        row = {"시점": idx[t]}
        for col in ["닮은꼴", "기세", "반등주의", "종합"]:
            top = s[col].nlargest(TOPN).index
            row[col] = np.nan if np.isnan(f[t, top]).any() else float(np.mean(f[t, top] > 0))
        rows.append(row)
    return scores, pd.DataFrame(rows).set_index("시점")


# ------------------------------------------------------------------ 구글 시트 기록 (선택)
FC_TAB = "forecasts"
FC_COLS = ["기록시각", "기준일", "기간", "순위", "캐릭터", "이름", "예상확률"]


@st.cache_resource(show_spinner=False)
def get_ws():
    try:
        url = st.secrets["SHEET_URL"]
        if "gcp_service_account_json" in st.secrets:
            import json

            creds = json.loads(st.secrets["gcp_service_account_json"])
        else:
            creds = dict(st.secrets["gcp_service_account"])
    except Exception:  # noqa: BLE001
        return None
    import gspread

    sh = gspread.service_account_from_dict(creds).open_by_url(url)
    try:
        ws = sh.worksheet(FC_TAB)
    except gspread.WorksheetNotFound:
        ws = sh.add_worksheet(FC_TAB, rows=3000, cols=len(FC_COLS))
    if ws.row_values(1) != FC_COLS:
        ws.update([FC_COLS], "A1")
    return ws


@st.cache_data(ttl=300, show_spinner=False)
def load_forecasts() -> pd.DataFrame:
    try:
        ws = get_ws()
        if ws is None:
            return pd.DataFrame(columns=FC_COLS)
        return pd.DataFrame(ws.get_all_records())
    except Exception:  # noqa: BLE001
        return pd.DataFrame(columns=FC_COLS)


def period_key(period: str, day) -> str:
    d = pd.Timestamp(day)
    if period == "다음 주":
        y, w, _ = d.isocalendar()
        return f"{y}-W{w:02d}"
    return d.strftime("%Y-%m")


def log_lists(base_day: pd.Timestamp, lists: dict) -> str:
    """이번 주(다음 주 명단) / 이번 달(1·2개월 명단)이 시트에 아직 없으면 한 번만 기록한다."""
    try:
        ws = get_ws()
    except Exception as e:  # noqa: BLE001
        return f"시트 연결 실패: {e}"
    if ws is None:
        return "시트가 연결되지 않아 명단을 기록하지 않았어요."
    recs = load_forecasts()
    have = set()
    if len(recs):
        have = {(str(r["기간"]), period_key(str(r["기간"]), r["기준일"])) for _, r in recs.iterrows()}
    now = pd.Timestamp.now(tz="Asia/Seoul").strftime("%Y-%m-%d %H:%M")
    rows, added = [], []
    for period, items in lists.items():
        if (period, period_key(period, base_day)) in have:
            continue
        added.append(period)
        for rank, (tk, prob) in enumerate(items, 1):
            rows.append([now, base_day.strftime("%Y-%m-%d"), period, rank, tk, INFO[tk]["name"], round(prob, 2)])
    if not rows:
        return "📝 이번 명단은 이미 시트에 기록돼 있어요."
    try:
        ws.append_rows(rows, value_input_option="USER_ENTERED")
        load_forecasts.clear()
        return f"📝 {', '.join(added)} 명단을 시트에 새로 기록했어요. 기간이 지나면 📝 성적표 탭에서 자동으로 채점돼요."
    except Exception as e:  # noqa: BLE001
        return f"시트 기록 실패: {e}"


def realized(px: pd.DataFrame, start, offset):
    """기준일부터 offset 뒤까지 각 캐릭터가 평균(중앙값)보다 얼마나 잘 컸는지. 아직 안 지났으면 None."""
    s = pd.Timestamp(start)
    end = s + offset
    if end > px.index[-1]:
        return None
    r = px.loc[:end].iloc[-1] / px.loc[:s].iloc[-1] - 1
    return r - r.median()


# ------------------------------------------------------------------ 데이터 준비
@st.cache_data(ttl=60 * 60, show_spinner=False)
def load_prices():
    """실제 기록을 못 받으면 연습용 데이터로 대신한다 (실패도 1시간 기억해서 매번 기다리지 않게)."""
    try:
        return load_real(), False
    except Exception:  # noqa: BLE001
        return load_demo(), True


prices, demo = load_prices()

TICKERS = list(prices.columns)
base_day = prices.index[-1]
ENG = {}
for name, p in PERIODS.items():
    idx, R, W, F, partial = build_engine(prices, p["freq"], p["win"], (p["h"],))
    now_t = len(idx) - 1
    hist_scores, bt = run_history(prices, name)
    now = scores_at(R, W, F[p["h"]], now_t, p["h"])
    now.index = TICKERS
    ENG[name] = dict(p, idx=idx, R=R, W=W, F=F[p["h"]], partial=partial, now_t=now_t, now=now, hist=hist_scores, bt=bt)


def when(name: str, t: int) -> str:
    e = ENG[name]
    if t == e["now_t"] and e["partial"]:
        return "지금"
    d = e["idx"][t]
    return d.strftime("%y.%m.%d") if e["freq"] != "ME" else d.strftime("%Y.%m")


def top_list(name: str, s: pd.DataFrame | None = None) -> list:
    s = ENG[name]["now"] if s is None else s
    return list(s["종합"].nlargest(TOPN).index)


def streak(name: str, tk: str) -> int:
    """직전 시점들에 연속으로 명단에 있었던 횟수."""
    e = ENG[name]
    j, n = TICKERS.index(tk), 0
    for t in range(e["now_t"] - 1, -1, -1):
        s = e["hist"].get(t)
        if s is None or j not in s["종합"].nlargest(TOPN).index:
            break
        n += 1
    return n


def pct_top(rank_pct: float) -> str:
    return f"상위 {max(1, round((1 - rank_pct) * 100))}%"


# ------------------------------------------------------------------ 화면
st.title("📊 대시보드")
st.caption(f"캐릭터 {len(TICKERS)}명의 성장기 · 기준일 {base_day:%Y-%m-%d}")
if demo:
    st.warning("실제 기록을 불러오지 못해서 무작위로 만든 연습용 데이터를 보여 주고 있어요.")

with st.expander("👋 처음이세요? 이 앱은 이렇게 봐요", expanded=not st.session_state.get("seen_guide")):
    st.session_state["seen_guide"] = True
    st.markdown(
        "- **캐릭터** 50명은 각자 매일 조금씩 크거나 작아져요. 그 기록이 캐릭터의 **성장기**예요.\n"
        "- **잘 컸다** = 같은 기간에 50명 중 **가운데(평균) 캐릭터보다 더 컸다**는 뜻이에요. "
        "모두가 같이 큰 날도 있으니, 남들보다 잘 컸는지로 봐요.\n"
        "- 앱은 **지금 1년 흐름과 닮았던 다른 캐릭터들의 옛날 모습**을 찾아서, 그 친구들이 그다음에 잘 컸는지 봐요. "
        "닮은꼴이 대부분 잘 컸다면 이 캐릭터도 잘 클 가능성이 있다고 보고 **유망주**로 뽑아요.\n"
        "- 📝 **성적표**에서 예전에 뽑은 유망주가 진짜로 잘 컸는지 확인할 수 있어요. 맞힌 비율이 50%면 동전 던지기와 같아요.\n"
        "- ⏳ **타임머신**에서는 과거의 어느 날 유망주들에게 돈을 맡겼다면 지금 얼마가 됐을지 계산해 볼 수 있어요.\n\n"
        "**보는 순서:** 🌱 유망주에서 명단 보기 → 📖 성장기에서 궁금한 캐릭터 자세히 보기 → 📝 성적표에서 예측이 맞았는지 확인 → ⏳ 타임머신으로 돈으로 환산해 보기"
    )

tab1, tab2, tab3, tab4 = st.tabs(["🌱 유망주", "📖 성장기", "📝 성적표", "⏳ 타임머신"])


def card(name: str, rank: int, tk: str):
    e = ENG[name]
    s = e["now"]
    prob = s.loc[tk, "닮은꼴"]
    st_n = streak(name, tk)
    badge = f" · ⭐ {st_n + 1}번 연속 명단" if st_n >= 1 else ""
    reasons = []
    if not np.isnan(prob):
        reasons.append(f"닮은꼴 {K}명 중 **{round(prob * K)}명**이 그다음 {e['h']}{e['unit']} 동안 잘 컸어요")
    reasons.append(f"1년 기세 {pct_top(s['기세'].rank(pct=True)[tk])}")
    if s["반등주의"].rank(pct=True)[tk] < 0.3:
        reasons.append("다만 직전에 갑자기 많이 올라서 살짝 감점")
    with st.container(border=True):
        st.markdown(f"**{rank}. {label(tk)}**{badge}  \n{cls_name(tk)} · {INFO[tk]['intro']}")
        st.caption(" · ".join(reasons))


# ------------------------------------------------------------------ 탭1 유망주
with tab1:
    period = st.radio("언제를 볼까요?", list(PERIODS), index=1, horizontal=True, key="pick_period")
    e = ENG[period]
    st.subheader(f"🌱 {period} 잘 클 것 같은 캐릭터 {TOPN}명")
    st.caption(
        "점수 = 🔮 닮은꼴들이 그다음에 잘 컸는지(절반) + 💪 지난 1년 꾸준히 잘 컸는지(30%) + "
        "🔁 직전에 반짝 오르지 않았는지(20%)"
    )
    for rank, tk in enumerate(top_list(period), 1):
        card(period, rank, tk)
    hit = e["bt"]["종합"].mean()
    st.info(
        f"참고로 과거에 같은 방법으로 뽑은 {period} 유망주는 평균 **{hit:.0%}**가 실제로 잘 컸어요 "
        f"(50%면 동전 던지기). 자세한 건 📝 성적표 탭에서 볼 수 있어요."
    )
    st.caption("궁금한 캐릭터는 📖 성장기 탭에서 골라 자세히 보세요.")
    class_guide()
    if not demo:
        st.caption(
            log_lists(
                base_day,
                {n: [(tk, float(ENG[n]["now"].loc[tk, "닮은꼴"])) for tk in top_list(n)] for n in PERIODS},
            )
        )

# ------------------------------------------------------------------ 탭2 성장기
with tab2:
    order = sorted(TICKERS, key=lambda t: INFO[t]["name"])
    first = top_list("1개월 뒤")[0]
    tk = st.selectbox("캐릭터 고르기", order, index=order.index(first), format_func=label)
    i = TICKERS.index(tk)
    em = ENG["1개월 뒤"]

    last_year = prices[tk].iloc[-252:]
    year_growth = last_year.iloc[-1] / last_year.iloc[0] - 1
    trend_all = prices.iloc[-1] / prices.iloc[-252] - 1
    vol_all = prices.resample("ME").last().pct_change().iloc[-12:].std()
    hi_vol = vol_all[tk] > vol_all.median()
    if trend_all[tk] > trend_all.median():
        persona = "🔥 폭주형 · 크게 흔들리면서 크게 컸어요" if hi_vol else "🐢 꾸준형 · 조용히 착실하게 컸어요"
    else:
        persona = "🎢 롤러코스터형 · 많이 흔들렸고 아직 주춤해요" if hi_vol else "😴 잠꾸러기형 · 조용히 쉬는 중이에요"
    total_growth = prices.iloc[-1] / prices.bfill().iloc[0] - 1
    lv = int(1 + 98 * total_growth.rank(pct=True)[tk])
    window = prices.iloc[-252:]
    mdd_all = (window / window.cummax() - 1).min()

    st.markdown(f"## {label(tk)}")
    st.markdown(f"{cls_name(tk)} · {INFO[tk]['intro']}  \n**Lv.{lv}** · {persona}")
    st.caption("레벨 = 10년 동안 얼마나 컸는지를 50명 안에서 줄 세운 값 (Lv.1~99). 성격 = 최근 1년 성장과 흔들림으로 정해요.")

    c1, c2 = st.columns(2)
    c1.metric("🌱 1년 성장", f"{year_growth:+.0%}", f"50명 가운데값 {trend_all.median():+.0%}", delta_color="off")
    c2.metric("💪 기세", pct_top(em["now"]["기세"].rank(pct=True)[tk]), help="지난 1년 동안 평균보다 얼마나 꾸준히 잘 컸는지 (50명 중 순위)")
    c3, c4 = st.columns(2)
    c3.metric("🛡️ 안정감", pct_top(1 - vol_all.rank(pct=True)[tk]), help="1년 동안 덜 흔들릴수록 높아요")
    c4.metric("❤️ 넘어진 폭", f"{mdd_all[tk]:.0%}", f"50명 가운데값 {mdd_all.median():.0%}", delta_color="off",
              help="1년 중 가장 높았던 때에서 가장 많이 떨어졌던 폭. 작을수록 튼튼해요")

    st.markdown("#### 📈 최근 1년 성장 곡선")
    st.line_chart((last_year / last_year.iloc[0] * 100).rename("1년 전 = 100"), height=220)
    st.caption("1년 전 크기를 100으로 놓고 그린 선이에요. 120이면 1년 동안 20% 컸다는 뜻이에요.")

    st.markdown("#### 📅 달마다 어땠나")
    R1 = em["R"]
    T1 = len(em["idx"])
    ex_row = R1[-12:, i]
    m_ret = prices[tk].resample("ME").last().pct_change().iloc[-12:].to_numpy()

    def chapter(x):
        return "🚀 급성장" if x > 0.05 else "🌱 성장" if x > 0 else "🌧️ 주춤" if x > -0.05 else "⛈️ 시련"

    tbl = pd.DataFrame(
        {
            "달": [when("1개월 뒤", T1 - 12 + k) for k in range(12)],
            "자기 성장": m_ret,
            "가운데값보다": ex_row,
            "그달 이야기": [chapter(x) for x in ex_row],
        }
    ).iloc[::-1]
    st.dataframe(tbl.style.format({"자기 성장": "{:+.1%}", "가운데값보다": "{:+.1%}"}), hide_index=True, width="stretch")
    st.caption("'가운데값보다'가 +면 그달에 50명 중 가운데 캐릭터보다 더 컸다는 뜻이에요.")

    st.markdown("#### 🔮 닮은꼴로 보는 앞날")
    hp = st.radio("언제를 볼까요?", list(PERIODS), index=1, horizontal=True, key="analog_period")
    e = ENG[hp]
    an = analogs_all(e["W"], e["F"], e["now_t"], e["h"])[i]
    if not an:
        st.info("닮은꼴을 찾을 만큼 기록이 충분하지 않아요.")
    else:
        wins = sum(a[3] > 0 for a in an)
        st.markdown(
            f"지금 **{INFO[tk]['name']}**의 1년 흐름과 가장 닮았던 **다른 캐릭터 {len(an)}명의 옛날 1년**을 찾았어요. "
            f"그중 **{wins}명**이 그다음 {e['h']}{e['unit']} 동안 잘 컸어요."
        )
        verdict = "잘 클 가능성이 높은 편" if wins >= 7 else "잘 클 가능성이 조금 높은 편" if wins >= 6 else "반반" if wins >= 5 else "주춤할 가능성이 있는 편"
        st.markdown(f"➡️ 닮은꼴로 보면 **{verdict}**이에요.")
        L, h = e["win"], e["h"]
        chart = pd.DataFrame(index=range(-L + 1, h + 1), dtype=float)
        chart.index.name = f"{e['unit']} (0 = 지금)"
        chart.loc[-L + 1 : 0, f"⭐ {INFO[tk]['name']} (지금)"] = e["W"][e["now_t"], i]
        for t_e, j, _, _ in an[:5]:
            path = list(e["W"][t_e, j]) + list(np.cumsum(e["R"][t_e + 1 : t_e + 1 + h, j]) + e["W"][t_e, j][-1])
            chart[f"{INFO[TICKERS[j]]['name']} ({e['idx'][t_e]:%y.%m})"] = path
        st.line_chart(chart * 100, height=260)
        st.caption(
            "선 = 가운데값보다 누적으로 얼마나 더 컸는지(%). 0 왼쪽은 1년 흐름, 0 오른쪽은 닮은꼴들의 '그다음' 이야기예요. "
            "가장 닮은 5명만 그렸어요."
        )
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "닮은꼴": label(TICKERS[j]),
                        "클래스": cls_name(TICKERS[j]) + (" (같은 클래스)" if INFO[TICKERS[j]]["cls"] == INFO[tk]["cls"] else ""),
                        "닮았던 1년": f"{e['idx'][t_e - L + 1]:%Y.%m}~{e['idx'][t_e]:%Y.%m}",
                        "그다음": f,
                        "결과": "✅ 잘 큼" if f > 0 else "❌ 주춤",
                    }
                    for t_e, j, _, f in an
                ]
            ).style.format({"그다음": "{:+.1%}"}),
            hide_index=True,
            width="stretch",
        )
    class_guide()

# ------------------------------------------------------------------ 탭3 성적표
with tab3:
    st.markdown(
        "예전에 뽑았던 유망주가 **진짜로 잘 컸는지** 확인하는 곳이에요. "
        "그때 알 수 있던 기록만으로 뽑았기 때문에, 미래를 훔쳐보지 않은 공정한 채점이에요."
    )
    rp = st.radio("어떤 명단을 볼까요?", list(PERIODS), index=1, horizontal=True, key="report_period")
    e = ENG[rp]
    bt = e["bt"]

    st.markdown(f"#### 🎯 {rp} 유망주, 얼마나 맞았나")
    m1, m2, m3 = st.columns(3)
    m1.metric("평균 적중률", f"{bt['종합'].mean():.0%}", help="매번 뽑은 10명 중 실제로 잘 큰 비율의 평균")
    m2.metric("최근 1년", f"{bt['종합'].dropna().iloc[-(52 if e['freq'] != 'ME' else 12):].mean():.0%}")
    m3.metric("채점 횟수", f"{bt['종합'].notna().sum()}번")
    st.caption("50%면 동전 던지기와 같아요. 55%만 넘어도 꽤 괜찮은 편이에요.")

    # 지난 유망주 성적표: 날짜를 고르면 그때 명단과 실제 결과
    done_t = [t for t in e["hist"] if not np.isnan(bt.loc[e["idx"][t], "종합"])]
    if done_t:
        pick = st.selectbox(
            "📋 지난 명단 하나 골라서 보기",
            done_t[::-1],
            format_func=lambda t: f"{when(rp, t)} 에 뽑은 {rp} 유망주",
        )
        s = e["hist"][pick]
        rows = []
        for rank, j in enumerate(s["종합"].nlargest(TOPN).index, 1):
            f = e["F"][pick, j]
            rows.append({"순위": rank, "캐릭터": label(TICKERS[j]), "클래스": cls_name(TICKERS[j]), "실제 결과": f,
                         "채점": "✅ 잘 컸어요" if f > 0 else "❌ 주춤했어요"})
        rdf = pd.DataFrame(rows)
        st.markdown(f"**{sum(r['실제 결과'] > 0 for r in rows)} / {TOPN}명 적중**")
        st.dataframe(rdf.style.format({"실제 결과": "{:+.1%}"}), hide_index=True, width="stretch")
        st.caption("'실제 결과'는 그 기간 동안 50명 가운데값보다 얼마나 더 컸는지예요.")

    st.markdown("#### 📊 매번 몇 명이나 맞혔나 (최근 3년)")
    n_recent = 36 if e["freq"] == "ME" else 156
    recent = (bt["종합"].dropna().iloc[-n_recent:] * TOPN).round()
    recent.index = recent.index.strftime("%y.%m.%d" if e["freq"] != "ME" else "%y.%m")
    st.bar_chart((recent - TOPN / 2).rename("5명 기준 몇 명 더 맞혔나"), height=200)
    st.caption("막대가 위로 가면 10명 중 5명보다 더 맞힌 거예요 (동전 던지기보다 잘함).")

    with st.expander("🔬 방법별로 비교해 보기"):
        comp = pd.DataFrame(
            {
                "방법": ["🔮 닮은꼴만", "💪 기세만", "🔁 반등주의만", "⭐ 셋을 합친 점수 (지금 쓰는 방법)"],
                "평균 적중률": [bt[c].mean() for c in ["닮은꼴", "기세", "반등주의", "종합"]],
            }
        )
        st.dataframe(comp.style.format({"평균 적중률": "{:.0%}"}), hide_index=True, width="stretch")
        st.caption("어떤 방법이 이 캐릭터들에게 잘 맞았는지 보여 줘요. 나중에 비중을 바꿔 보는 재미로 이어갈 수 있어요.")

    st.markdown("#### 📝 시트에 기록된 진짜 예측")
    recs = load_forecasts()
    if not len(recs):
        st.caption("아직 기록이 없어요. 시트가 연결돼 있으면 매주·매달 처음 열 때 그때 명단이 자동으로 기록되고, 기간이 지나면 여기서 채점돼요.")
    else:
        out, cache = [], {}
        for _, r in recs.iterrows():
            per = str(r["기간"])
            if per not in PERIODS:
                continue
            key = (str(r["기준일"]), per)
            if key not in cache:
                cache[key] = realized(prices, str(r["기준일"]), PERIODS[per]["offset"])
            ex_s = cache[key]
            tkr = str(r["캐릭터"])
            if ex_s is None or tkr not in ex_s:
                res = "⏳ 기다리는 중"
            else:
                res = f"{'✅' if ex_s[tkr] > 0 else '❌'} {ex_s[tkr]:+.1%}"
            out.append({"기준일": r["기준일"], "명단": per, "순위": r["순위"], "캐릭터": r["이름"], "결과": res})
        out = pd.DataFrame(out)
        if len(out):
            done = out[~out["결과"].str.startswith("⏳")]
            if len(done):
                st.metric("진짜 예측 적중률", f"{done['결과'].str.startswith('✅').mean():.0%}", f"{len(done)}건 채점됨", delta_color="off")
            st.dataframe(out.iloc[::-1], hide_index=True, width="stretch")


# ------------------------------------------------------------------ 탭4 타임머신
@st.cache_data(show_spinner=False)
def bar_returns(px: pd.DataFrame, freq: str) -> np.ndarray:
    return px.resample(freq).last().pct_change().to_numpy()


def grow(rr: np.ndarray, a: int, b: int, cols) -> float:
    """a시점 끝에 똑같이 나눠 맡기고 b시점 끝까지 그대로 뒀을 때 몇 배가 되는지 (기록 없는 캐릭터는 빼고 평균)."""
    if b <= a:
        return 1.0
    g = np.prod(1 + rr[a + 1 : b + 1][:, cols], axis=0)
    return float(np.nanmean(g)) if np.isfinite(g).any() else 1.0


def simulate(name: str, t0: int):
    """t0부터 지금까지: 매번 새 명단으로 갈아타기 / 첫 명단 그대로 두기 / 50명 모두 고르게."""
    e = ENG[name]
    rr = bar_returns(prices, e["freq"])
    h, last = e["h"], e["now_t"]
    everyone = list(range(len(TICKERS)))
    first = list(e["hist"][t0]["종합"].nlargest(TOPN).index)
    swap, alln = [1.0], [1.0]
    sv = av = 1.0
    log = []
    t = t0
    while t < last:
        nxt = min(t + h, last)
        picks = list(e["hist"][t]["종합"].nlargest(TOPN).index)
        for k in range(t + 1, nxt + 1):
            swap.append(sv * grow(rr, t, k, picks))
            alln.append(av * grow(rr, t, k, everyone))
        g, ga = grow(rr, t, nxt, picks), grow(rr, t, nxt, everyone)
        log.append({"갈아탄 날": when(name, t), "맡긴 캐릭터": ", ".join(INFO[TICKERS[j]]["name"] for j in picks),
                    "그 기간 유망주": g - 1, "그 기간 50명": ga - 1})
        sv, av = sv * g, av * ga
        t = nxt
    hold = [1.0] + [grow(rr, t0, k, first) for k in range(t0 + 1, last + 1)]
    dates = [e["idx"][k] for k in range(t0, last + 1)]
    dates[-1] = min(dates[-1], prices.index[-1])
    df = pd.DataFrame({"swap": swap, "hold": hold, "all": alln}, index=pd.DatetimeIndex(dates))
    return df, pd.DataFrame(log)


@st.cache_data(show_spinner="시작한 날마다 결과를 계산하는 중...")
def all_starts(name: str, day: str) -> pd.DataFrame:
    e = ENG[name]
    rows = []
    for t0 in sorted(e["hist"]):
        if t0 >= e["now_t"]:
            continue
        df, _ = simulate(name, t0)
        rows.append({"시작": e["idx"][t0], "유망주": df["swap"].iloc[-1], "50명": df["all"].iloc[-1]})
    return pd.DataFrame(rows).set_index("시작")


def won(x: float) -> str:
    return f"{x:,.0f}원"


with tab4:
    st.markdown(
        "**과거의 어느 날로 돌아가서**, 그때 앱이 뽑았을 유망주 10명에게 돈을 똑같이 나눠 맡겼다면 "
        "**지금은 얼마가 됐을까요?** 같은 돈을 50명 모두에게 고르게 나눠 맡긴 경우와 비교해요."
    )
    labels = {"다음 주": "매주 새 명단으로 갈아타기", "1개월 뒤": "매달 새 명단으로 갈아타기", "2개월 뒤": "두 달마다 새 명단으로 갈아타기"}
    sp = st.radio("어떤 명단을 쓸까요?", list(PERIODS), index=1, horizontal=True, key="sim_period",
                  format_func=lambda n: f"{n} 명단")
    e = ENG[sp]
    amount = st.number_input("맡길 돈 (원)", min_value=10_000, max_value=10_000_000_000, value=1_000_000, step=100_000)
    starts = [t for t in sorted(e["hist"]) if t < e["now_t"]]
    back = {"다음 주": 52, "1개월 뒤": 12, "2개월 뒤": 12}[sp]
    default = max(0, len(starts) - back)

    def ago(t):
        n = e["now_t"] - t
        return f"{when(sp, t)} (약 {n}{e['unit']} 전)" if e["freq"] == "ME" else f"{when(sp, t)} (약 {n}주 전)"

    t0 = st.selectbox("언제로 돌아갈까요?", starts[::-1], index=len(starts) - 1 - default, format_func=ago)
    df, log = simulate(sp, t0)
    v = df * amount
    sw, ho, al = v.iloc[-1]

    st.markdown(f"#### ⏳ {when(sp, t0)}에 {won(amount)}을 맡겼다면, 지금은")
    c1, c2 = st.columns(2)
    c1.metric(f"🔄 {labels[sp]}", won(sw), f"{sw / amount - 1:+.1%}")
    c2.metric("📌 그때 10명 그대로 두기", won(ho), f"{ho / amount - 1:+.1%}")
    st.metric("👥 50명 모두에게 고르게 (비교 기준)", won(al), f"{al / amount - 1:+.1%}")

    diff = sw - al
    if diff >= 0:
        st.success(f"유망주로 갈아탔다면 50명에게 고르게 맡긴 것보다 **{won(diff)} 더** 불어났어요.")
    else:
        st.error(f"이 시기에는 유망주로 갈아탄 것이 50명에게 고르게 맡긴 것보다 **{won(-diff)} 덜** 불어났어요.")

    chart = v.rename(columns={"swap": f"🔄 {labels[sp]}", "hold": "📌 그대로 두기", "all": "👥 50명 고르게"})
    st.line_chart(chart, height=260)
    st.caption("선이 위에 있을수록 돈이 더 많이 불어난 거예요.")

    with st.expander(f"🔄 갈아탄 기록 보기 ({len(log)}번)"):
        st.dataframe(log.iloc[::-1].style.format({"그 기간 유망주": "{:+.1%}", "그 기간 50명": "{:+.1%}"}),
                     hide_index=True, width="stretch")

    st.markdown("#### 📅 시작한 날에 따라 얼마나 달라질까?")
    summ = all_starts(sp, str(base_day.date()))
    win_rate = (summ["유망주"] > summ["50명"]).mean()
    st.markdown(
        f"돌아갈 수 있는 **{len(summ)}개 시점** 각각에서 시작해 지금까지 갈아탔다면, "
        f"**{win_rate:.0%}**의 시점에서 50명에게 고르게 맡긴 것보다 나았어요."
    )
    bars = ((summ["유망주"] - summ["50명"]) * 100).rename("50명보다 몇 % 더 불었나")
    bars.index = bars.index.strftime("%y.%m.%d" if e["freq"] != "ME" else "%y.%m")
    st.bar_chart(bars, height=200)
    st.caption("막대 하나 = 그날 시작했을 때의 결과. 위로 가면 유망주가 나았고, 아래로 가면 50명 고르게가 나았던 시기예요.")
    st.info(
        "과거에 잘 맞았다고 앞으로도 그렇다는 보장은 없어요. 시기에 따라 좋을 때와 나쁠 때가 섞여 있으니, "
        "위 막대에서 둘 다 보고 판단해 주세요. 수수료나 세금 같은 비용은 빼고 계산했어요."
    )

st.divider()
st.caption("과거 기록으로 계산한 재미용 참고 자료예요. 미래를 보장하지 않아요.")
