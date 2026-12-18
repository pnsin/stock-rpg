# AI 주식 장부 📈

AI가 장기 우상향 종목(미국 대형주 40 + ETF 10)을 골라 매달 가상으로 사서 보유하고, S&P500을 그냥 들고 있는 것보다 나았는지를 날짜별 표로 보여 주어 AI에 대한 신뢰를 쌓는 장부. 나중에 자동매매로 넘어갈지 판단하는 기초 자료입니다. 휴대폰에서 보기 좋게 만들었습니다.

## 화면 (탭 3개)
- **매매 장부**: 계산기(시작 달과 금액을 고르면 "AI 따라 하기 / S&P500 / 첫 달 그대로"가 지금 얼마인지), 신뢰 점수(적중률, S&P500 대비 초과수익, 최대 낙폭), 종목 × 매수월 표(초록 이익, 빨강 손실, 흰 칸 진행 중), 매수 하나를 골라 '왜 샀나(산 날 기록)'와 '결과 분석(S&P500 대비, 맞은 지표, 크게 움직인 날의 실적·뉴스)'
- **성적**: AI 장부 vs S&P500 vs 50종목 모두의 누적 수익률, 3개월·6개월·1년별 적중률·초과수익·손익
- **시장 지도**: 히트맵(칸 크기 = 시가총액, 색 = 오늘/1주/1개월 등락률, ★ = AI 보유 중). 칸을 누르면 그 종목의 AI 매수 기록

## AI 매매 규칙
매달 첫 거래일 종가 기준으로 지표 7개(1년 모멘텀, 3개월 수익률, 200일선, 52주 고점 대비, 변동성, 업종 흐름, S&P500 추세)로 '1년 뒤 S&P500보다 더 오를 가능성'을 계산해 상위 10종목을 10만 원씩 삽니다. 예측 방법(로지스틱 회귀)은 그날 이전에 1년 결과가 이미 나온 기록으로만 맞춥니다(미래 정보 없음). 수수료·환전 0.25% 반영, 세금 전.

장부는 구글 시트 `ledger` 탭에 매수 1건 = 한 줄로 저장됩니다. 처음 만들 때 지난 5년을 같은 규칙으로 '과거 재현'해 채우고, 그 뒤로는 매달 첫 거래일 이후 앱을 처음 열 때 '실시간'으로 추가합니다. 과거 재현은 지금 살아남은 대형주로만 계산해 실제보다 좋게 나올 수 있습니다.

> 투자 권유가 아닙니다.

## 실행
```
pip install -r requirements.txt
streamlit run app.py
```
실제 기록(yfinance, 10년)을 못 받으면 연습용 무작위 데이터로 자동 전환합니다.

> 재미·학습용이며 투자 조언이 아닙니다. 화면 문구에는 주식/게임 같은 단어를 쓰지 않습니다.

## 비밀번호
공개 저장소라 비밀번호는 코드에 넣지 않습니다. 아래처럼 Secrets에만 설정하세요. 설정이 없으면 앱은 잠긴 상태로 남습니다.
- Streamlit Cloud: 앱 Settings → Secrets → `APP_PASSWORD = "원하는비밀번호"`
- 로컬: `.streamlit/secrets.toml` 에 같은 줄 추가 (이 파일은 .gitignore 처리됨)

## 구글 시트 기록 (선택)
AI 매수 기록은 구글 시트의 `ledger` 탭에 저장됩니다. (예전 `records`, `forecasts`, `notes` 탭은 그대로 둡니다.) Secrets가 없으면 이 기기의 `ledger_local.csv`에 저장합니다.

1. Google Cloud 콘솔에서 프로젝트를 만들고 **Google Sheets API**와 **Google Drive API**를 켭니다.
2. IAM → 서비스 계정을 만들고, 키(JSON)를 내려받습니다.
3. 기록할 구글 시트를 서비스 계정 이메일(`...@...iam.gserviceaccount.com`)에 **편집자**로 공유합니다.
4. Streamlit Cloud → 앱 Settings → Secrets에 아래 두 줄 묶음을 추가하고, 따옴표 세 개 사이에 내려받은 JSON 파일 내용을 통째로 붙여넣습니다.

```toml
SHEET_URL = "https://docs.google.com/spreadsheets/d/..."
gcp_service_account_json = '''
{ ...JSON 파일 내용 전체... }
'''
```

또는 JSON의 값을 TOML로 옮겨 적어도 됩니다.

```toml
SHEET_URL = "https://docs.google.com/spreadsheets/d/..."

[gcp_service_account]
type = "service_account"
project_id = "..."
private_key_id = "..."
private_key = "-----BEGIN PRIVATE KEY-----\n...\n-----END PRIVATE KEY-----\n"
client_email = "...@....iam.gserviceaccount.com"
client_id = "..."
token_uri = "https://oauth2.googleapis.com/token"
```
