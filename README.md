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
