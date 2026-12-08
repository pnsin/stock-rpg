# S&P500 주식 RPG ⚔️

S&P500 종목을 캐릭터로 보고, 월간 상승/하락 랭킹과 "노력치"(일별 차트 지표)를 텍스트로 즐기는 Streamlit 게임.

- 🏆 월간 랭킹: 상승/하락 TOP 20, 이달의 MVP·추락·노력왕
- 🔎 캐릭터 도감: 종목별 최근 12개월 스탯
- 🎯 예측 게임: 과거 월말로 돌아가 상승 5 / 하락 5를 고르고 채점
- 📊 백테스트: 노력치 공식의 실제 적중률 (50%면 동전 던지기)

## 실행
```
pip install -r requirements.txt
streamlit run app.py
```
왼쪽 사이드바에서 "실제 시세(yfinance)" 또는 "데모" 모드를 선택합니다.

## 배포
GitHub에 올린 뒤 https://share.streamlit.io 에서 이 저장소의 `app.py`를 지정하면 웹에서 실행됩니다.

> 게임/학습용이며 투자 조언이 아닙니다.

## 로드맵
- [ ] 노력치 공식 개선·가중치 조정 UI
- [ ] 점수/칭호 저장(리더보드)
- [ ] 섹터별 길드 랭킹

## 비밀번호
공개 저장소라 비밀번호는 코드에 넣지 않습니다. 아래처럼 Secrets에만 설정하세요. 설정이 없으면 앱은 잠긴 상태로 남습니다.
- Streamlit Cloud: 앱 Settings → Secrets → `APP_PASSWORD = "원하는비밀번호"`
- 로컬: `.streamlit/secrets.toml` 에 같은 줄 추가 (이 파일은 .gitignore 처리됨)

## 구글 시트 기록 (선택)
예측 탭에서 제출한 결과를 구글 시트의 `records` 탭에 한 줄씩 쌓고, 누적 평균 점수를 앱에 보여 줍니다. Secrets가 없으면 이 기능은 꺼져 있습니다.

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
