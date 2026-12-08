# 캐릭터 성장기 대시보드 📊

S&P500 대표 종목 50개를 캐릭터로 보고, 차트를 캐릭터의 **성장기**로 읽는 Streamlit 앱.
핵심은 하나: **과거 성장 패턴으로 앞으로 잘 클 캐릭터(유망주)를 추리고, 그 예측이 맞았는지 기록하는 것.**

## 화면
- 🌱 **유망주**: 다음 주 / 1개월 뒤 / 2개월 뒤 잘 클 것 같은 캐릭터 10명. 이유 한 줄, 연속 명단 ⭐ 표시
- 📖 **성장기**: 캐릭터 한 명의 1년 성장 곡선, 월별 기록, 레벨·성격·스탯, 닮은꼴 캐릭터들과 그다음 이야기
- ⏳ **타임머신**: 과거 어느 날 그때의 유망주 10명에게 돈을 똑같이 나눠 맡겼다면 지금 얼마일지 (매번 갈아타기 / 그대로 두기 / 50명 고르게 비교), 시작 시점별로 얼마나 달라지는지
- 📝 **성적표**: 과거 매 시점 그때 기록만으로 뽑은 명단이 실제로 잘 컸는지 (지난 명단 하나씩 열어보기, 방법별 비교), 시트에 기록된 진짜 예측의 자동 채점

## 예측 방법
"잘 컸다" = 같은 기간에 50개 중 중앙값보다 더 오름.
1. **닮은꼴**: 지금 1년(월 12칸 / 주 52칸) 누적 곡선과 가장 가까운 *다른* 캐릭터들의 과거 1년 구간 10개(캐릭터당 1개)를 찾아, 그 뒤 1주·1달·2달 결과 중 잘 큰 비율
2. **기세**: 지난 1년(마지막 한 칸 제외) 동안 중앙값 대비 누적 성장 (모멘텀)
3. **반등주의**: 직전 한 칸에 급등했으면 감점 (단기 반전)

종합 점수 = 0.5 × 닮은꼴 + 0.3 × 기세 + 0.2 × 반등주의 (각각 50명 안 순위). 닮은꼴은 그 시점에 결과가 이미 알려진 구간만 쓰므로 미래를 훔쳐보지 않는다.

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
매주·매달 처음 앱을 열 때 그때의 유망주 명단을 구글 시트의 `forecasts` 탭에 기록하고, 기간이 지나면 성적표 탭에서 자동 채점합니다. (예전 예측 기록 `records` 탭은 그대로 둡니다.) Secrets가 없으면 이 기능은 꺼져 있습니다.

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
