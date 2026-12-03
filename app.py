import re
import streamlit as st
import google.generativeai as genai

# 이모티콘(이모지) 개수를 최대 3개로 제한하는 후처리 함수
def limit_emojis(text: str, max_count: int = 3) -> str:
    emoji_pattern = re.compile(
        "["
        "\U0001F300-\U0001F5FF"  # 기호 및 픽토그램
        "\U0001F600-\U0001F64F"  # 감정 표현 이모티콘
        "\U0001F680-\U0001F6FF"  # 교통 및 지도 기호
        "\U0001F700-\U0001F77F"
        "\U0001F780-\U0001F7FF"
        "\U0001F800-\U0001F8FF"
        "\U0001F900-\U0001F9FF"  # 추가 이모티콘
        "\U0001FA00-\U0001FA6F"
        "\U0001FA70-\U0001FAFF"
        "\U00002702-\U000027B0"
        "\U00002600-\U000026FF"
        "]+",
        flags=re.UNICODE
    )
    count = 0

    def replacer(match):
        nonlocal count
        result = ""
        for ch in match.group(0):
            if count < max_count:
                result += ch
                count += 1
        return result

    return emoji_pattern.sub(replacer, text)


# 1. 페이지 스타일 설정 (블랙 & 골드 + 하얀색 입력창)
st.set_page_config(page_title="WithMember AI 마스터", layout="centered")
st.markdown("""
    <style>
    .main { background-color: #000000; color: #D4AF37; }
    div.stButton > button:first-child { background-color: #D4AF37; color: black; border: None; font-weight: bold; }
    label { color: #D4AF37 !important; }
    /* 입력창 하얀색 고정 */
    .stTextInput>div>div>input, .stTextArea>div>div>textarea { background-color: #FFFFFF !important; color: #000000 !important; }
    </style>
    """, unsafe_allow_html=True)

st.title("🏆 WithMember AI 리뷰 마스터")

# 2. API 키 시스템 연동
api_key = st.secrets.get("GEMINI_API_KEY") or st.sidebar.text_input("Gemini API Key 등록", type="password")

if api_key:
    genai.configure(api_key=api_key)

    try:
        # TTS, 오디오, 이미지, 임베딩 등 특수 목적 모델 제외하고 텍스트 생성 모델만 필터링
        text_models = [
            m.name for m in genai.list_models()
            if 'generateContent' in m.supported_generation_methods
            and not any(k in m.name.lower() for k in ['tts', 'audio', 'image', 'embedding'])
        ]

        if not text_models:
            st.error("현재 등록된 API 키에 연결된 텍스트 생성 모델이 없습니다.")
        else:
            target_model = None
            for preferred in [
                'models/gemini-2.5-flash',
                'models/gemini-2.0-flash',
                'models/gemini-1.5-flash',
                'models/gemini-1.5-pro',
                'models/gemini-pro'
            ]:
                if preferred in text_models:
                    target_model = preferred
                    break

            if not target_model:
                target_model = text_models[0]

            st.success("AI 시스템 연동 완료 🟢")
            st.caption(f"연결된 모델: {target_model}")

            with st.form("review_form"):
                st.subheader("📝 플레이어 정보 등록")
                store_region = st.text_input("매장 지역", placeholder="예: 대구 달서구 장기동")
                store_name = st.text_input("매장명", placeholder="예: 동경생고기")
                place_link = st.text_input("플레이스 링크", placeholder="예: https://map.naver.com/v5/...")
                main_keywords = st.text_input("메인 키워드 (제목용, 2개 권장)", placeholder="예: 대구 장기동 맛집, 장기동 육회")
                detail_keywords = st.text_area("상세 키워드 (본문용, 5개 권장)", placeholder="예: 당일 도축, 신선함, 친절한 사장님, 주차 편리, 프라이빗 룸")

                submitted = st.form_submit_button("리뷰 데이터 등록")

            if submitted:
                if not store_region or not store_name or not place_link or not main_keywords or not detail_keywords:
                    st.warning("매장 지역, 매장명, 플레이스 링크, 메인/상세 키워드를 모두 등록해 주세요.")
                else:
                    with st.spinner("실제 블로거처럼 자연스럽게 리뷰를 작성 중입니다..."):
                        try:
                            generation_config = genai.types.GenerationConfig(
                                temperature=0.85,
                                top_p=0.95,
                            )
                            model = genai.GenerativeModel(
                                model_name=target_model,
                                generation_config=generation_config
                            )

                            prompt = f"""
너는 평소 일상을 기록하고 좋은 곳을 발견하면 솔직하게 공유하는 2030 네이버 블로거야.
아래 매장 정보를 보고, 광고 티가 나거나 AI가 쓴 티가 전혀 안 나도록 실제 방문 후기처럼 자연스럽고 생생하게 작성해 줘.

[매장 정보]
- 매장 지역: {store_region}
- 매장명: {store_name}
- 플레이스 링크: {place_link}
- 메인 키워드 (제목에 자연스럽게 포함): {main_keywords}
- 상세 키워드 (본문 흐름에 녹여서 포함): {detail_keywords}

[작성 가이드 - 반드시 지킬 것]
1. 제목: 첫 줄에 '{main_keywords}'를 자연스럽게 녹여서 클릭하고 싶은 블로그 제목 1개만 적어줘. (제목 앞에 '제목:' 같은 라벨 붙이지 말 것)
2. 말투 & 문체:
   - 친근한 해요체("~했어요", "~더라고요", "~했답니다", "~인 거 있죠?")를 섞어서 진짜 사람이 수다 떨듯 편하게 써줘.
   - AI가 자주 쓰는 딱딱하고 과장된 표현은 절대 금지! (예: "완벽한 조화를 이룹니다", "최고의 선택이 될 것입니다", "방문해 보시는 건 어떨까요?", "잊지 못할 경험을 선사합니다", "서론-본론-결론" 같은 티 나는 구조 금지)
3. 가독성 & 이모티콘 개수 제한:
   - 한 문단이 너무 길지 않게 2~3줄마다 엔터(줄바꿈)를 자주 넣어서 모바일로 읽기 편하게 작성해.
   - 이모티콘은 남발하지 말고 전체 글의 도입부, 중간 포인트, 마무리 쪽에 딱 2~3개만 자연스럽게 넣어줘. (예: 😊, 👍, ✨ 등 담백하게 2~3개만 배치)
4. 내용 전개:
   - 방문하게 된 계기 → 매장 첫인상과 분위기 → 상세 키워드({detail_keywords})를 활용한 구체적인 이용 후기 → 재방문 의사 및 위치 안내 순서로 물 흐르듯 이어지게 써줘.
   - 글 중간이나 마무리 쪽에 '{store_region}' 위치 언급과 함께 아래 링크('{place_link}')를 참고하라는 안내를 자연스럽게 넣어줘.
5. 출력 형식 제한:
   - 볼드체 기호(**), 샵 기호(###) 같은 마크다운 기호는 본문에 절대 쓰지 마.
   - 맨 마지막 줄에만 메인 키워드와 상세 키워드 단어들을 띄어쓰기 없는 '#해시태그' 형태로 쭉 나열해 줘.
                            """
                            response = model.generate_content(prompt)

                            # 마크다운 기호 제거 + 이모티콘 최대 3개로 제한
                            raw_text = (response.text or "").replace("**", "").replace("###", "").replace("##", "")
                            clean_text = limit_emojis(raw_text, max_count=3)

                            st.success("리뷰 데이터 등록 완료 🟢")
                            st.markdown("---")

                            st.text_area("✨ 완성된 리뷰 (박스 안쪽을 클릭하고 전체 복사하세요)", value=clean_text, height=550)

                        except Exception as e:
                            st.error(f"리뷰 등록 중 오류가 발생했습니다: {e}")
    except Exception as e:
        st.error(f"API 연결 초기화 중 오류가 발생했습니다: {e}")
else:
    st.info("왼쪽 사이드바에 API 키를 등록해 주세요.")
