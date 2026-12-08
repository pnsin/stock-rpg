"""월간 랭킹 & 예측 대시보드 (Streamlit)

실행:  streamlit run app.py
"""
from io import StringIO

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="대시보드", page_icon="📊", layout="centered", initial_sidebar_state="collapsed"
)

# ------------------------------------------------------------------ 휴대폰용 스타일
st.markdown(
    """
<style>
header[data-testid="stHeader"], [data-testid="stToolbar"], footer, #MainMenu,
[data-testid="stSidebarCollapsedControl"] {display: none !important;}
.block-container {padding: 0.8rem 0.8rem 3rem !important; max-width: 560px;}
h3 {font-size: 1.15rem !important; margin: 0.6rem 0 0.3rem !important;}
/* 탭: 한 줄로 가로 스크롤, 손가락으로 누르기 쉬운 크기 */
[data-baseweb="tab-list"] {gap: 0; overflow-x: auto; position: sticky; top: 0; z-index: 99;
  background: var(--background-color, inherit);}
[data-baseweb="tab"] {flex: 1 0 auto; min-height: 46px; padding: 0 0.7rem; justify-content: center;}
[data-baseweb="tab"] p {font-size: 0.95rem;}
/* 버튼과 입력칸 키우기 */
.stButton button, .stFormSubmitButton button {width: 100%; min-height: 48px; font-size: 1rem; border-radius: 12px;}
[data-baseweb="select"] > div {min-height: 46px;}
/* 카드 */
.m-stats {display: flex; gap: 6px; margin: 4px 0 10px;}
.m-stat {flex: 1; border: 1px solid rgba(128,128,128,.25); border-radius: 12px; padding: 8px 6px; text-align: center;}
.m-stat .v {font-size: 1.15rem; font-weight: 700; line-height: 1.3;}
.m-stat .l {font-size: 0.72rem; opacity: .65;}
.m-card {display: flex; align-items: center; gap: 10px; padding: 9px 12px; margin: 6px 0;
  border: 1px solid rgba(128,128,128,.22); border-radius: 12px;}
.m-card .rk {width: 1.6rem; text-align: center; font-weight: 700; opacity: .6;}
.m-card .mid {flex: 1; min-width: 0;}
.m-card .mid b {font-size: 1rem;}
.m-card small {display: block; font-size: 0.74rem; opacity: .65; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;}
.m-card .val {text-align: right; font-weight: 700; font-size: 1.02rem; white-space: nowrap;}
.m-card .val small {font-weight: 400;}
.m-note {padding: 10px 12px; margin: 6px 0; border-radius: 12px; background: rgba(128,128,128,.10); font-size: 0.92rem;}
.up {color: #e5484d;} .down {color: #3e7bfa;}
</style>
""",
    unsafe_allow_html=True,
)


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

# ------------------------------------------------------------------ 구글 시트 기록 (선택)
# st.secrets 에 SHEET_URL 과 [gcp_service_account] 가 있을 때만 켜진다. 없으면 조용히 꺼진다.
RECORD_TAB = "records"
RECORD_COLS = ["기록시각", "데이터", "기준달", "결과달", "상승선택", "하락선택", "내점수", "공식점수", "시장중앙값"]


@st.cache_resource(show_spinner=False)
def get_record_ws():
    try:
        url = st.secrets["SHEET_URL"]
        if "gcp_service_account_json" in st.secrets:  # 키 JSON 파일 내용을 통째로 붙여넣은 경우
            import json

            creds = json.loads(st.secrets["gcp_service_account_json"])
        else:
            creds = dict(st.secrets["gcp_service_account"])
    except Exception:  # noqa: BLE001
        return None
    import gspread

    sh = gspread.service_account_from_dict(creds).open_by_url(url)
    try:
        ws = sh.worksheet(RECORD_TAB)
    except gspread.WorksheetNotFound:
        ws = sh.add_worksheet(RECORD_TAB, rows=1000, cols=len(RECORD_COLS))
    if ws.row_values(1) != RECORD_COLS:
        ws.update([RECORD_COLS], "A1")
    return ws


def save_record(row: list) -> str | None:
    """기록에 성공하면 None, 실패하면 이유를 돌려준다."""
    try:
        ws = get_record_ws()
        if ws is None:
            return "시트가 연결되지 않았어요 (Secrets 설정 필요)."
        ws.append_row(row, value_input_option="USER_ENTERED")
        load_records.clear()
        return None
    except Exception as e:  # noqa: BLE001
        return f"시트 기록 실패: {e}"


@st.cache_data(ttl=300, show_spinner=False)
def load_records() -> pd.DataFrame:
    try:
        ws = get_record_ws()
        if ws is None:
            return pd.DataFrame(columns=RECORD_COLS)
        return pd.DataFrame(ws.get_all_records())
    except Exception:  # noqa: BLE001
        return pd.DataFrame(columns=RECORD_COLS)


SECTOR_CLASS = {
    "Information Technology": "마법사 🧙",
    "Health Care": "성직자 ✝️",
    "Financials": "상인 💰",
    "Energy": "전사 ⚔️",
    "Industrials": "기사 🛡️",
    "Consumer Discretionary": "음유시인 🎻",
    "Consumer Staples": "농부 🌾",
    "Communication Services": "소환사 📡",
    "Utilities": "연금술사 ⚗️",
    "Materials": "대장장이 🔨",
    "Real Estate": "건축가 🏰",
}

DEMO_TICKERS = (
    "AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO JPM V UNH XOM LLY MA HD PG COST "
    "JNJ ABBV MRK CVX KO PEP BAC WMT CRM NFLX AMD ORCL ADBE TMO LIN MCD CSCO "
    "ACN ABT DIS WFC GE INTU QCOM TXN CAT AMGN IBM VZ PFE NEE HON UNP LOW "
    "SPGI RTX GS BKNG AXP T ISRG PGR MS ELV DE ETN LMT MMC BLK C SYK TJX "
    "ADP CB NKE MDT UPS SO DUK MO BA GILD ZTS CME EOG SLB FCX NEM DOW PLD"
).split()
DEMO_SECTORS = list(SECTOR_CLASS.keys())


# ------------------------------------------------------------------ 데이터
@st.cache_data(ttl=60 * 60 * 24, show_spinner="목록 가져오는 중...")
def load_universe():
    import requests

    url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
    html = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=20).text
    df = pd.read_html(StringIO(html))[0]
    df["Symbol"] = df["Symbol"].str.replace(".", "-", regex=False)
    return df[["Symbol", "Security", "GICS Sector"]].rename(
        columns={"Symbol": "ticker", "Security": "name", "GICS Sector": "sector"}
    )


@st.cache_data(ttl=60 * 60 * 12, show_spinner="가격 데이터 내려받는 중... (처음엔 1~2분 걸릴 수 있어요)")
def load_real(max_n: int):
    import yfinance as yf

    uni = load_universe().head(max_n)
    px = yf.download(
        uni["ticker"].tolist(), period="3y", auto_adjust=True, progress=False, threads=True
    )["Close"]
    px = px.dropna(axis=1, thresh=int(len(px) * 0.9)).ffill().dropna(how="all")
    uni = uni[uni["ticker"].isin(px.columns)].set_index("ticker")
    return px[uni.index], uni


@st.cache_data
def load_demo():
    rng = np.random.default_rng(7)
    days = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=800)
    n = len(DEMO_TICKERS)
    drift = rng.normal(0.0004, 0.0003, n)
    vol = rng.uniform(0.01, 0.03, n)
    market = rng.normal(0, 0.007, len(days))[:, None]
    r = drift + market + rng.normal(0, 1, (len(days), n)) * vol
    px = pd.DataFrame(100 * np.exp(np.cumsum(r, axis=0)), index=days, columns=DEMO_TICKERS)
    uni = pd.DataFrame(
        {
            "name": [f"{t} (데모)" for t in DEMO_TICKERS],
            "sector": [DEMO_SECTORS[i % len(DEMO_SECTORS)] for i in range(n)],
        },
        index=DEMO_TICKERS,
    )
    return px, uni


# ------------------------------------------------------------------ 스탯 계산
def max_streak(mat: np.ndarray) -> np.ndarray:
    cur = np.zeros(mat.shape[1])
    best = np.zeros(mat.shape[1])
    for row in mat:
        cur = (cur + 1) * row
        best = np.maximum(best, cur)
    return best


def month_stats(px: pd.DataFrame, period: pd.Period) -> pd.DataFrame:
    mask = px.index.to_period("M") == period
    daily = px.pct_change()
    d = daily[mask]
    above = (px > px.rolling(20).mean())[mask]
    n = len(d)
    up = (d > 0).sum()
    down = (d < 0).sum()
    big_up = (d > 0.02).sum()
    big_down = (d < -0.02).sum()
    streak = max_streak((d > 0).to_numpy(dtype=float))
    ret = (1 + d.fillna(0)).prod() - 1
    out = pd.DataFrame(
        {
            "수익률": ret,
            "상승일": up,
            "하락일": down,
            "연속상승": streak,
            "20일선위": above.sum(),
            "치명타(+2%)": big_up,
            "피격(-2%)": big_down,
            "변동성": d.std() * np.sqrt(21),
        }
    )
    up_ratio = up / (up + down).replace(0, np.nan)
    ma_ratio = above.sum() / n
    streak_n = np.minimum(streak, 7) / 7
    crit = np.clip(0.5 + (big_up - big_down) / n * 2, 0, 1)
    out["노력치"] = 100 * (0.45 * up_ratio + 0.25 * ma_ratio + 0.15 * streak_n + 0.15 * crit)
    out["노력치"] = out["노력치"].fillna(0)
    return out


def valid_months(px: pd.DataFrame) -> list:
    periods = px.index.to_period("M").unique()
    out = []
    for p in periods:
        first_pos = np.argmax(px.index.to_period("M") == p)
        n = (px.index.to_period("M") == p).sum()
        if first_pos >= 21 and n >= 15:
            out.append(p)
    return out


def level(score: float) -> str:
    return f"Lv.{int(score // 10) + 1}"


# ------------------------------------------------------------------ 화면 조각 (휴대폰 카드)
from html import escape


def pct_cls(x: float) -> str:
    return "up" if x > 0 else "down" if x < 0 else ""


def stat_row(items) -> None:
    """[(라벨, 값, css클래스)] 를 한 줄에 나란히 보여 준다. 좁은 화면에서도 세로로 쌓이지 않는다."""
    cells = "".join(
        f'<div class="m-stat"><div class="v {c}">{escape(str(v))}</div><div class="l">{escape(l)}</div></div>'
        for l, v, c in items
    )
    st.markdown(f'<div class="m-stats">{cells}</div>', unsafe_allow_html=True)


def card_list(rows) -> None:
    """[(순위, 제목, 부제, 값, 값아래, css클래스)] 를 카드 목록으로 보여 준다."""
    html = "".join(
        f'<div class="m-card"><div class="rk">{escape(str(rk))}</div>'
        f'<div class="mid"><b>{escape(t)}</b><small>{escape(sub)}</small></div>'
        f'<div class="val {c}">{escape(v)}<small>{escape(vs)}</small></div></div>'
        for rk, t, sub, v, vs, c in rows
    )
    st.markdown(html, unsafe_allow_html=True)


# ------------------------------------------------------------------ 설정 (사이드바 대신 접이식)
with st.expander("⚙️ 설정", expanded=False):
    mode = st.radio("데이터", ["실제 시세 (yfinance)", "데모 (가짜 데이터)"], horizontal=True)
    max_n = st.slider("불러올 종목 수", 30, 500, 150, 10, disabled=mode.startswith("데모"))

try:
    if mode.startswith("실제"):
        prices, uni = load_real(max_n)
    else:
        prices, uni = load_demo()
except Exception as e:  # noqa: BLE001
    st.error(f"실제 시세를 가져오지 못했어요: {e}\n\n인터넷 연결을 확인하거나 '데모' 모드를 써보세요.")
    st.stop()

months = valid_months(prices)
if len(months) < 3:
    st.error("데이터 기간이 너무 짧아요.")
    st.stop()

if mode.startswith("데모"):
    st.caption("⚠️ 지금은 무작위로 만든 가짜 데이터입니다.")

tab1, tab2, tab3, tab4 = st.tabs(["🏆 랭킹", "🔎 도감", "🎯 예측", "📊 검증"])


def char_name(t):
    sec = uni.loc[t, "sector"]
    return f"{t} · {uni.loc[t, 'name']} [{SECTOR_CLASS.get(sec, '모험가')}]"


def short_name(t):
    """선택칸 칩에 들어가는 짧은 이름."""
    return f"{t} · {uni.loc[t, 'name']}"


def cls_of(t):
    return SECTOR_CLASS.get(uni.loc[t, "sector"], "모험가")


# ------------------------------------------------------------------ 탭1 랭킹
with tab1:
    sel = st.selectbox("결산할 달", months[::-1], format_func=str, key="rank_month")
    st_ = month_stats(prices, sel)
    avg = st_["수익률"].mean()
    up_n = int((st_["수익률"] > 0).sum())
    stat_row([
        ("상승", f"{up_n}명", "up"),
        ("하락", f"{len(st_) - up_n}명", "down"),
        ("평균", f"{avg:+.1%}", pct_cls(avg)),
    ])

    side = st.segmented_control(
        "랭킹", ["🔥 상승", "💀 하락"], default="🔥 상승", key="rank_side", label_visibility="collapsed"
    )
    ranked = st_.sort_values("수익률", ascending=(side == "💀 하락")).head(20)

    def rank_rows(df, start):
        return [
            (
                i, tk, f"{uni.loc[tk, 'name']} · {cls_of(tk)}",
                f"{r['수익률']:+.1%}", f"{level(r['노력치'])} · 노력 {r['노력치']:.0f}", pct_cls(r["수익률"]),
            )
            for i, (tk, r) in enumerate(df.iterrows(), start)
        ]

    card_list(rank_rows(ranked.head(10), 1))
    with st.expander("11~20위 더 보기"):
        card_list(rank_rows(ranked.iloc[10:], 11))

    st.markdown("### 📜 이번 달 이야기")
    best = st_["수익률"].idxmax()
    worst = st_["수익률"].idxmin()
    hard = st_["노력치"].idxmax()
    card_list([
        ("🥇", f"MVP · {best}", f"{uni.loc[best, 'name']} · {cls_of(best)}",
         f"{st_.loc[best, '수익률']:+.1%}", f"{int(st_.loc[best, '상승일'])}일 상승", "up"),
        ("📉", f"추락 · {worst}", f"{uni.loc[worst, 'name']} · {cls_of(worst)}",
         f"{st_.loc[worst, '수익률']:+.1%}", f"{int(st_.loc[worst, '하락일'])}일 하락", "down"),
        ("💪", f"노력왕 · {hard}", f"{uni.loc[hard, 'name']} · {cls_of(hard)}",
         f"{st_.loc[hard, '노력치']:.0f}점", f"최대 {int(st_.loc[hard, '연속상승'])}연속 상승", ""),
    ])

# ------------------------------------------------------------------ 탭2 도감
with tab2:
    t = st.selectbox("캐릭터 선택", list(prices.columns), format_func=short_name)
    rows = []
    for p in months[-12:]:
        s = month_stats(prices, p).loc[t]
        rows.append({"달": str(p), **s.to_dict()})
    hist = pd.DataFrame(rows).set_index("달")
    cur = hist.iloc[-1]
    st.markdown(
        f'<div class="m-note"><b>{escape(t)}</b> · {escape(cls_of(t))}<br>'
        f'<small>{escape(str(uni.loc[t, "name"]))} · 최근 달 {hist.index[-1]}</small></div>',
        unsafe_allow_html=True,
    )
    stat_row([
        ("수익률", f"{cur['수익률']:+.1%}", pct_cls(cur["수익률"])),
        ("노력치", f"{cur['노력치']:.0f}", ""),
        ("레벨", level(cur["노력치"]), ""),
        ("상승/하락", f"{int(cur['상승일'])}/{int(cur['하락일'])}", ""),
    ])
    line = prices[t].tail(130).rename("종가").rename_axis("날짜").reset_index()
    st.altair_chart(
        alt.Chart(line).mark_line(strokeWidth=2).encode(
            x=alt.X("날짜:T", title=None, axis=alt.Axis(format="%m/%d", labelAngle=0, tickCount=4)),
            y=alt.Y("종가:Q", title=None, scale=alt.Scale(zero=False)),
            tooltip=[alt.Tooltip("날짜:T", format="%Y-%m-%d"), alt.Tooltip("종가:Q", format=",.2f")],
        ).properties(height=220),
        width="stretch",
    )
    st.caption("최근 약 6개월 종가")
    st.markdown("### 최근 12달")
    hist_view = hist[["수익률", "노력치", "상승일", "하락일"]].iloc[::-1]
    st.dataframe(
        hist_view.style.format({"수익률": "{:+.1%}", "노력치": "{:.0f}", "상승일": "{:.0f}", "하락일": "{:.0f}"}),
        width="stretch",
    )

# ------------------------------------------------------------------ 탭3 예측
with tab3:
    st.markdown(
        '<div class="m-note">어떤 달 <b>말일</b>로 돌아가서, <b>다음 달에 중앙값보다 오를 5명 / 못할 5명</b>을 고르세요. '
        "제출하면 바로 채점해요.</div>",
        unsafe_allow_html=True,
    )
    game_months = months[:-1]
    gm = st.selectbox("기준 달 (이 달 말일에 서 있다고 가정)", game_months[::-1], key="game_month")
    now_stats = month_stats(prices, gm)
    nxt = months[months.index(gm) + 1]

    with st.expander(f"💡 {gm} 노력치 힌트"):
        hint_side = st.segmented_control(
            "힌트", ["상위 10", "하위 10"], default="상위 10", key="hint_side", label_visibility="collapsed"
        )
        hint = now_stats.sort_values("노력치", ascending=(hint_side == "하위 10")).head(10)
        card_list([
            (i, tk, cls_of(tk), f"노력 {r['노력치']:.0f}", f"그 달 {r['수익률']:+.1%}", "")
            for i, (tk, r) in enumerate(hint.iterrows(), 1)
        ])

    with st.form("game"):
        ups = st.multiselect("📈 상승 후보 5명", list(prices.columns), max_selections=5, format_func=short_name,
                             placeholder="눌러서 고르기")
        downs = st.multiselect("📉 하락 후보 5명", list(prices.columns), max_selections=5, format_func=short_name,
                               placeholder="눌러서 고르기")
        go = st.form_submit_button("제출하고 결과 보기", type="primary", width="stretch")

    if go:
        if len(ups) != 5 or len(downs) != 5 or set(ups) & set(downs):
            st.warning("상승 5명, 하락 5명을 겹치지 않게 골라주세요.")
        else:
            res = month_stats(prices, nxt)["수익률"]
            med = res.median()
            rows, score = [], 0
            for tk, side in [(x, "상승") for x in ups] + [(x, "하락") for x in downs]:
                hit = (res[tk] > med) if side == "상승" else (res[tk] < med)
                score += 10 if hit else 0
                rows.append(("✅" if hit else "❌", tk, f"{side} 예측", f"{res[tk]:+.1%}", str(nxt), pct_cls(res[tk])))
            st.success(f"{nxt} 결과 — 점수 **{score} / 100** (시장 중앙값 {med:+.1%})")
            card_list(rows)
            ai_up = now_stats["노력치"].nlargest(5).index
            ai_dn = now_stats["노력치"].nsmallest(5).index
            ai = int((res[ai_up] > med).sum() + (res[ai_dn] < med).sum()) * 10
            st.info(f"참고: 노력치 공식 자동 선택(TOP5 상승/BOTTOM5 하락)의 같은 달 점수는 **{ai} / 100** 이었어요.")
            title = "예언가 🔮" if score >= 70 else "견습 모험가 🗡️" if score >= 50 else "초보 모험가 🌱"
            st.write(f"칭호: **{title}**")
            err = save_record([
                pd.Timestamp.now(tz="Asia/Seoul").strftime("%Y-%m-%d %H:%M"),
                "실제" if mode.startswith("실제") else "데모",
                str(gm), str(nxt), ", ".join(ups), ", ".join(downs), score, ai, round(float(med), 4),
            ])
            if err:
                st.caption(err)
            else:
                st.caption("📝 결과를 구글 시트에 기록했어요.")

    recs = load_records()
    if len(recs):
        st.divider()
        st.markdown("### 📝 누적 기록")
        stat_row([
            ("기록 수", f"{len(recs)}회", ""),
            ("내 평균", f"{pd.to_numeric(recs['내점수'], errors='coerce').mean():.0f}점", ""),
            ("공식 평균", f"{pd.to_numeric(recs['공식점수'], errors='coerce').mean():.0f}점", ""),
        ])
        with st.expander("기록 전체 보기"):
            cols = [c for c in ["기록시각", "기준달", "내점수", "공식점수"] if c in recs.columns]
            st.dataframe(recs.iloc[::-1][cols], width="stretch", hide_index=True)

# ------------------------------------------------------------------ 탭4 백테스트
with tab4:
    st.markdown(
        '<div class="m-note">매달 말 <b>노력치 상위 20%</b>를 상승, <b>하위 20%</b>를 하락으로 '
        "예측했다면 다음 달에 어땠는지 과거 전체로 확인해요.</div>",
        unsafe_allow_html=True,
    )
    rows = []
    for p in months[:-1]:
        nx = months[months.index(p) + 1]
        s = month_stats(prices, p)["노력치"]
        r = month_stats(prices, nx)["수익률"]
        k = max(int(len(s) * 0.2), 1)
        top_i, bot_i = s.nlargest(k).index, s.nsmallest(k).index
        med = r.median()
        rows.append(
            {
                "달": str(nx),
                "상위20% 수익률": r[top_i].mean(),
                "하위20% 수익률": r[bot_i].mean(),
                "차이": r[top_i].mean() - r[bot_i].mean(),
                "상위 적중": (r[top_i] > med).mean(),
                "하위 적중": (r[bot_i] < med).mean(),
            }
        )
    bt = pd.DataFrame(rows).set_index("달")
    hit = (bt["상위 적중"].mean() + bt["하위 적중"].mean()) / 2
    stat_row([
        ("평균 적중률", f"{hit:.1%}", ""),
        ("상위-하위 차이", f"{bt['차이'].mean():+.2%}", pct_cls(bt["차이"].mean())),
        ("+였던 달", f"{(bt['차이'] > 0).mean():.0%}", ""),
    ])
    bars = bt["차이"].rename_axis("달").reset_index()
    st.altair_chart(
        alt.Chart(bars).mark_bar().encode(
            x=alt.X("달:N", title=None, axis=alt.Axis(labelAngle=-90, labelOverlap=True)),
            y=alt.Y("차이:Q", title=None, axis=alt.Axis(format="%")),
            color=alt.condition(alt.datum["차이"] > 0, alt.value("#e5484d"), alt.value("#3e7bfa")),
            tooltip=["달", alt.Tooltip("차이:Q", format="+.1%")],
        ).properties(height=220),
        width="stretch",
    )
    st.caption("막대: 달마다 상위20% 평균 수익률 − 하위20% 평균 수익률. 적중률 50%면 동전 던지기와 같아요.")
    with st.expander("달별 자세히 보기"):
        st.dataframe(
            bt[["차이", "상위 적중", "하위 적중"]].iloc[::-1].style.format(
                {"차이": "{:+.1%}", "상위 적중": "{:.0%}", "하위 적중": "{:.0%}"}
            ),
            width="stretch",
        )

st.caption("학습용입니다. 투자 조언이 아니며, 노력치는 미래 수익을 보장하지 않습니다.")
