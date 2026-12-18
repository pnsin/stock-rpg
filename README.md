# 주식 예측 노트 📈

종목 하나를 골라 **1주/1개월 뒤 상승·하락**을 앱과 내가 각각 예측하고, 기간이 지나면 자동으로 채점해 **왜 맞았는지·틀렸는지** 보여 주는 Streamlit 앱. 휴대폰에서 보기 좋게 만들었습니다.

## 화면 (탭 3개)
- **예측하기**: 시장 지도(히트맵: 칸 크기 = 시가총액, 색 = 오늘/1주/1개월 등락률, 섹터별 묶음, 미국 대형주 40 + ETF 10)에서 칸을 눌러 종목 고르기 → 1년 주가 차트 → 앱 예측(상승 확률)과 평소 상승 확률 → 쉬운 말 조언(추세, RSI, 52주 고점, 지수 분위기, 실적 발표 예정) → 내 예측(상승/하락) + 한 줄 이유 저장
- **결과 확인**: 예측 카드 목록. 마감 전은 D-n과 지금까지 수익률, 마감 후는 맞음/틀림. 펼치면 지수 대비 움직임, 그때 지표 중 맞은 것·틀린 것, 크게 움직인 날의 실적 발표와 뉴스 제목
- **내 성적**: 내 적중률 · 앱 적중률 · '무조건 상승'이었다면의 적중률

## 예측 방법
지표 9개(1·3개월 수익률, 1년 모멘텀, 200일선, RSI, 52주 고점 대비, 변동성, 지수 1개월 수익률, 지수 200일선)로 같은 시장 종목들의 지난 10년 기록에 로지스틱 회귀를 맞춰 '기간 뒤 상승 확률'을 냅니다. 그날까지의 기록만 씁니다. 대형 종목은 평소에도 오르는 날이 많아서, 적중률은 50%가 아니라 '무조건 상승'과 비교합니다.

> 투자 권유가 아닙니다. 실제 돈을 넣기 전에 기록을 충분히 쌓아 확인하세요.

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
예측을 저장하면 구글 시트의 `notes` 탭에 한 줄씩 기록됩니다. (예전 `records`, `forecasts` 탭은 그대로 둡니다.) Secrets가 없으면 이 기기의 `notes_local.csv`에 저장합니다.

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
