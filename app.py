import streamlit as st
import random
import json
import os
from langchain_openai import ChatOpenAI
from langchain.tools import tool
# More direct path to the executor
from langchain.agents.agent import AgentExecutor
from langchain.agents import create_openai_tools_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
# ============================================================
# 페이지 설정
# ============================================================
st.set_page_config(
    page_title="🍼 아가 보기 살아남기",
    page_icon="🍼",
    layout="centered",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;700;900&display=swap');

html, body, [class*="css"] {
    font-family: 'Noto Sans KR', sans-serif;
}

.main-header {
    background: linear-gradient(135deg, #ff9a9e 0%, #fecfef 50%, #ffecd2 100%);
    border-radius: 24px;
    padding: 32px;
    text-align: center;
    margin-bottom: 28px;
    box-shadow: 0 8px 32px rgba(255,154,158,0.35);
}

.main-header h1 {
    font-size: 2.6em;
    font-weight: 900;
    color: #b5005b;
    margin: 0;
    letter-spacing: -1px;
}

.main-header p {
    color: #e0748a;
    font-size: 1em;
    margin: 8px 0 0 0;
}

.baby-cry-box {
    background: #fff0f3;
    border-left: 6px solid #ff6b9d;
    border-radius: 16px;
    padding: 22px 26px;
    margin: 16px 0;
    animation: pulse 1.5s infinite;
}

@keyframes pulse {
    0% { box-shadow: 0 0 0 0 rgba(255,107,157,0.3); }
    70% { box-shadow: 0 0 0 12px rgba(255,107,157,0); }
    100% { box-shadow: 0 0 0 0 rgba(255,107,157,0); }
}

.baby-cry-box h2 {
    color: #cc0055;
    margin: 0 0 6px 0;
    font-size: 1.5em;
}

.chat-bubble-user {
    background: #0084ff;
    color: white;
    border-radius: 18px 18px 4px 18px;
    padding: 12px 18px;
    margin: 8px 0 8px auto;
    max-width: 80%;
    text-align: right;
    box-shadow: 0 2px 8px rgba(0,132,255,0.2);
}

.chat-bubble-parent {
    background: #f0f0f0;
    color: #222;
    border-radius: 18px 18px 18px 4px;
    padding: 12px 18px;
    margin: 8px auto 8px 0;
    max-width: 80%;
    text-align: left;
    box-shadow: 0 2px 8px rgba(0,0,0,0.08);
}

.hint-box {
    background: #fffbf0;
    border: 2px dashed #ffa500;
    border-radius: 16px;
    padding: 18px 22px;
    margin: 16px 0;
}

.result-correct {
    background: #5C5C5C;
    border: 3px solid #00c853;
    border-radius: 20px;
    padding: 28px;
    text-align: center;
    margin: 16px 0;
    box-shadow: 0 4px 20px rgba(0,200,83,0.2);
}

.result-wrong {
    background: #5C5C5C;
    border: 3px solid #ff3d00;
    border-radius: 20px;
    padding: 28px;
    text-align: center;
    margin: 16px 0;
    box-shadow: 0 4px 20px rgba(255,61,0,0.15);
}

.score-badge {
    display: inline-block;
    background: #ff6b9d;
    color: white;
    border-radius: 20px;
    padding: 6px 18px;
    font-weight: 700;
    font-size: 1em;
}

.question-counter {
    background: #f8f0ff;
    border-radius: 12px;
    padding: 10px 18px;
    text-align: center;
    font-size: 0.95em;
    color: #7b2fff;
    font-weight: 700;
    margin: 10px 0;
}

.stButton > button {
    border-radius: 12px !important;
    font-weight: 700 !important;
    font-family: 'Noto Sans KR', sans-serif !important;
    transition: all 0.2s !important;
}
</style>
""", unsafe_allow_html=True)

# ============================================================
# 게임 데이터
# ============================================================
CRY_REASONS = [
    {
        'key': 'hungry', 'label': '배가 고픔', 'answer_action': 'feed',
        'details': {'last_fed_hours': random.randint(3, 6), 'last_diaper_hours': random.randint(0, 2),
                    'last_nap_hours': random.randint(1, 3), 'mood_before_crying': '배고픔으로 보챔',
                    'physical_signs': '입을 쩝쩝거리고 손을 빰'}
    },
    {
        'key': 'diaper', 'label': '기저귀가 더러움', 'answer_action': 'diaper',
        'details': {'last_fed_hours': random.randint(0, 1), 'last_diaper_hours': random.randint(3, 5),
                    'last_nap_hours': random.randint(0, 2), 'mood_before_crying': '갑자기 찡그림',
                    'physical_signs': '다리를 버둥거리고 허리를 뒤틀음'}
    },
    {
        'key': 'sleepy', 'label': '졸림', 'answer_action': 'soothe_sleep',
        'details': {'last_fed_hours': random.randint(1, 2), 'last_diaper_hours': random.randint(0, 1),
                    'last_nap_hours': random.randint(4, 6), 'mood_before_crying': '눈을 비비고 하품함',
                    'physical_signs': '눈꺼풀이 무거워 보이고 귀를 잡아당김'}
    },
    {
        'key': 'burp', 'label': '트림이 필요함', 'answer_action': 'burp',
        'details': {'last_fed_hours': 0, 'last_diaper_hours': random.randint(1, 3),
                    'last_nap_hours': random.randint(1, 3), 'mood_before_crying': '수유 직후 보챔',
                    'physical_signs': '배를 잡고 몸을 웅크림'}
    },
    {
        'key': 'cuddle', 'label': '안아달라고 함', 'answer_action': 'cuddle',
        'details': {'last_fed_hours': random.randint(0, 2), 'last_diaper_hours': random.randint(0, 1),
                    'last_nap_hours': random.randint(0, 2), 'mood_before_crying': '혼자 있다가 갑자기 울음',
                    'physical_signs': '팔을 뻗으며 안아달라는 표시'}
    },
    {
        'key': 'cold', 'label': '춥거나 덥거나 불편함', 'answer_action': 'temperature',
        'details': {'last_fed_hours': random.randint(1, 3), 'last_diaper_hours': random.randint(0, 2),
                    'last_nap_hours': random.randint(0, 2), 'mood_before_crying': '몸을 떨거나 땀이 남',
                    'physical_signs': '피부가 차갑거나 붉음, 머리에 땀이 남'}
    },
    {
        'key': 'play', 'label': '놀고 싶어함', 'answer_action': 'play',
        'details': {'last_fed_hours': random.randint(0, 1), 'last_diaper_hours': random.randint(0, 1),
                    'last_nap_hours': random.randint(0, 2), 'mood_before_crying': '장난감을 바라보다 울음',
                    'physical_signs': '눈이 초롱초롱하고 손발을 활발히 움직임'}
    },
    {
        'key': 'pain', 'label': '배가 아프거나 가스가 참', 'answer_action': 'belly_massage',
        'details': {'last_fed_hours': random.randint(1, 3), 'last_diaper_hours': random.randint(2, 5),
                    'last_nap_hours': random.randint(0, 3), 'mood_before_crying': '갑자기 심하게 울기 시작함',
                    'physical_signs': '무릎을 배쪽으로 당기고 얼굴이 빨개짐'}
    },
    {
        'key': 'teething', 'label': '이가 나서 잇몸이 아픔', 'answer_action': 'teething_toy',
        'details': {'last_fed_hours': random.randint(0, 2), 'last_diaper_hours': random.randint(0, 2),
                    'last_nap_hours': random.randint(0, 3), 'mood_before_crying': '무언가를 계속 깨물려 함',
                    'physical_signs': '침을 많이 흘리고 잇몸이 부어 보임'}
    },
    {
        'key': 'overstimulated', 'label': '자극이 너무 많아 피곤함', 'answer_action': 'calm_quiet',
        'details': {'last_fed_hours': random.randint(0, 2), 'last_diaper_hours': random.randint(0, 1),
                    'last_nap_hours': random.randint(3, 5), 'mood_before_crying': '시끄러운 환경에서 갑자기 울기 시작함',
                    'physical_signs': '눈을 돌리고 몸을 뒤틀며 회피하는 행동'}
    },
]

ACTIONS = [
    {'key': 'feed', 'label': '🍼 수유하기 (먹이기)'},
    {'key': 'diaper', 'label': '👶 기저귀 갈기'},
    {'key': 'burp', 'label': '🫁 트림시키기'},
    {'key': 'soothe_sleep', 'label': '😴 재우기 (토닥토닥)'},
    {'key': 'cuddle', 'label': '🤗 안아주기'},
    {'key': 'temperature', 'label': '🌡️ 체온 조절하기 (옷 입히기/벗기기)'},
    {'key': 'play', 'label': '🎮 같이 놀아주기'},
    {'key': 'belly_massage', 'label': '💆 배 마사지하기'},
    {'key': 'teething_toy', 'label': '🦷 치발기 주기'},
    {'key': 'calm_quiet', 'label': '🤫 조용한 환경 만들어주기'},
]

# ============================================================
# 세션 상태 초기화
# ============================================================
def init_session():
    defaults = {
        'game_started': False,
        'game_over': False,
        'secret_reason': None,
        'correct_action': None,
        'baby_details': {},
        'questions_asked': 0,
        'max_questions': 3,
        'qa_history': [],
        'score': 0,
        'total_rounds': 0,
        'last_result': None,
        'api_key_set': False,
        'loading': False,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

init_session()

# ============================================================
# LangChain 에이전트 (캐시)
# ============================================================
@st.cache_resource
def get_llm(api_key):
    return ChatOpenAI(model='gpt-4o-mini', temperature=0.7, openai_api_key=api_key)


def get_baby_state(detail_type: str, baby_details: dict) -> str:
    if detail_type == 'last_fed':
        return f"마지막으로 수유한 지 {baby_details.get('last_fed_hours', '?')}시간이 지났습니다."
    elif detail_type == 'last_diaper':
        return f"마지막으로 기저귀를 간 지 {baby_details.get('last_diaper_hours', '?')}시간이 지났습니다."
    elif detail_type == 'last_nap':
        return f"마지막으로 잠을 잔 지 {baby_details.get('last_nap_hours', '?')}시간이 지났습니다."
    elif detail_type == 'mood':
        return f"울기 전 아기 상태: {baby_details.get('mood_before_crying', '알 수 없음')}"
    elif detail_type == 'physical':
        return f"아기의 신체 증상: {baby_details.get('physical_signs', '알 수 없음')}"
    return "알 수 없는 정보입니다."


def ask_baby_agent(question: str, api_key: str, baby_details: dict) -> str:
    """아기 에이전트에게 질문"""
    llm = get_llm(api_key)
    
    details_summary = (
        f"마지막 수유: {baby_details.get('last_fed_hours', '?')}시간 전, "
        f"마지막 기저귀: {baby_details.get('last_diaper_hours', '?')}시간 전, "
        f"마지막 낮잠: {baby_details.get('last_nap_hours', '?')}시간 전, "
        f"울기 전 행동: {baby_details.get('mood_before_crying', '모름')}, "
        f"신체 증상: {baby_details.get('physical_signs', '모름')}"
    )
    
    messages = [
        {"role": "system", "content": f"""
당신은 아기를 돌보는 부모님입니다. 지금 아기가 갑자기 울기 시작했습니다.
아기에 대한 정보: {details_summary}

베이비시터(플레이어)의 질문에 자연스럽게 답하세요.
- 한국어로만 답하세요
- 절대로 아기가 우는 이유를 직접 말하지 마세요
- 카카오톡 메시지처럼 짧고 자연스럽게 답하세요
- 요청한 정보만 알려주고, 힌트를 주지 마세요
        """},
        {"role": "user", "content": question}
    ]
    
    response = llm.invoke(messages)
    return response.content


def get_hint_from_agent(qa_history: list, api_key: str) -> str:
    """힌트 에이전트"""
    llm = get_llm(api_key)
    
    clues = "\n".join([f"Q: {item['question']} → A: {item['answer']}" for item in qa_history])
    
    messages = [
        {"role": "system", "content": """
당신은 경험 많은 육아 전문가입니다.
베이비시터가 수집한 단서들을 보고 미묘한 힌트를 제공합니다.
- 정답을 직접 알려주지 마세요
- 단서들을 종합해서 방향만 제시하세요
- 한국어로, 따뜻하고 전문적인 톤으로 2-3문장으로 답하세요
        """},
        {"role": "user", "content": f"다음 단서들을 보고 힌트를 주세요:\n{clues}"}
    ]
    
    response = llm.invoke(messages)
    return response.content


def evaluate_choice(action_key: str, correct_action: str, secret_reason: str, api_key: str) -> dict:
    """게임마스터 에이전트"""
    llm = get_llm(api_key)
    
    is_correct = action_key == correct_action
    action_label = next((a['label'] for a in ACTIONS if a['key'] == action_key), action_key)
    correct_label = next((a['label'] for a in ACTIONS if a['key'] == correct_action), correct_action)
    
    if is_correct:
        prompt = f"""플레이어가 '{action_label}'을 선택했고 정답입니다! 아기가 울던 이유는 '{secret_reason}'이었습니다.
        축하 메시지를 이모지와 함께 2-3문장으로 재미있게 한국어로 작성하세요."""
    else:
        prompt = f"""플레이어가 '{action_label}'을 선택했지만 틀렸습니다. 
        아기가 울던 이유는 '{secret_reason}'이었고, 정답은 '{correct_label}'이었습니다.
        위로와 격려의 메시지를 이모지와 함께 2-3문장으로 재미있게 한국어로 작성하세요."""
    
    messages = [
        {"role": "system", "content": "당신은 '아가 보기 살아남기' 게임의 게임마스터입니다. 항상 한국어로 답하세요."},
        {"role": "user", "content": prompt}
    ]
    
    response = llm.invoke(messages)
    return {'is_correct': is_correct, 'message': response.content}

# ============================================================
# 게임 로직
# ============================================================
def start_new_round():
    reason = random.choice(CRY_REASONS)
    # re-roll randomized fields
    details = {
        'last_fed_hours': random.randint(0, 6),
        'last_diaper_hours': random.randint(0, 5),
        'last_nap_hours': random.randint(0, 6),
        'mood_before_crying': reason['details']['mood_before_crying'],
        'physical_signs': reason['details']['physical_signs'],
    }
    # Override with reason-specific ranges
    details.update({k: v for k, v in reason['details'].items()
                    if not isinstance(v, int) or k in ('last_fed_hours', 'last_diaper_hours', 'last_nap_hours')})
    
    st.session_state.secret_reason = reason['label']
    st.session_state.correct_action = reason['answer_action']
    st.session_state.baby_details = reason['details'].copy()
    st.session_state.questions_asked = 0
    st.session_state.qa_history = []
    st.session_state.game_over = False
    st.session_state.game_started = True
    st.session_state.last_result = None
    st.session_state.total_rounds += 1

# ============================================================
# UI
# ============================================================

# 헤더
st.markdown("""
<div class="main-header">
    <h1>🍼 아가 보기 살아남기</h1>
    <p>Surviving a Toddler — AI 멀티에이전트 육아 게임</p>
</div>
""", unsafe_allow_html=True)

# 사이드바: API 키 & 점수
with st.sidebar:
    st.markdown("### ⚙️ 설정")
    api_key = st.text_input(
        "OpenAI API 키",
        type="password",
        placeholder="sk-...",
        help="OpenAI API 키를 입력하세요"
    )
    
    if api_key:
        os.environ['OPENAI_API_KEY'] = api_key
        st.session_state.api_key_set = True
        st.success("✅ API 키 설정됨")
    
    st.divider()
    st.markdown("### 🏆 점수판")
    st.markdown(f"""
    <div style="text-align:center;">
        <div class="score-badge">🏅 {st.session_state.score} / {st.session_state.total_rounds} 라운드</div>
    </div>
    """, unsafe_allow_html=True)
    
    if st.session_state.total_rounds > 0:
        rate = st.session_state.score / st.session_state.total_rounds * 100
        st.progress(rate / 100, text=f"성공률 {rate:.0f}%")
    
    st.divider()
    st.markdown("""
    ### 📖 게임 방법
    1. **게임 시작** 버튼 클릭
    2. 아기가 왜 우는지 부모님께 **최대 3번 질문**
    3. 💡 **힌트 받기**로 단서 종합
    4. **10가지 선택지**에서 정답 선택!
    
    ### 🤖 멀티 에이전트
    - 🍼 **아기 에이전트** — 부모님처럼 답변
    - 🧠 **게임마스터** — 정답 판정
    - 💡 **힌트 에이전트** — 단서 분석
    """)

# API 키 없으면 경고
if not st.session_state.api_key_set:
    st.warning("⚠️ 사이드바에서 OpenAI API 키를 입력해주세요!")
    st.stop()

# 게임 시작 버튼
col1, col2, col3 = st.columns([1, 2, 1])
with col2:
    if st.button("🍼 새 게임 시작!", use_container_width=True, type="primary"):
        start_new_round()
        st.rerun()

# 게임이 시작된 경우
if st.session_state.game_started:
    
    # 아기 울음 표시
    st.markdown("""
    <div class="baby-cry-box">
        <h2>😭 으아아아아앙!! 아기가 울고 있어요!</h2>
        <p style="color:#cc0055; margin:0;">부모님께 질문해서 이유를 파악하고, 올바른 행동을 선택하세요!</p>
    </div>
    """, unsafe_allow_html=True)
    
    # 질문 카운터
    remaining = st.session_state.max_questions - st.session_state.questions_asked
    st.markdown(f"""
    <div class="question-counter">
        💬 남은 질문 횟수: {remaining}번 / 총 {st.session_state.max_questions}번
    </div>
    """, unsafe_allow_html=True)
    
    # 채팅 기록
    if st.session_state.qa_history:
        st.markdown("#### 📱 부모님과의 대화")
        for item in st.session_state.qa_history:
            st.markdown(f"""
            <div class="chat-bubble-user">👤 {item['question']}</div>
            <div class="chat-bubble-parent">📱 {item['answer']}</div>
            """, unsafe_allow_html=True)
        st.markdown("")
    
    # 질문 입력 (게임 오버 아닌 경우)
    if not st.session_state.game_over:
        
        if remaining > 0:
            with st.form("question_form", clear_on_submit=True):
                question = st.text_input(
                    "부모님께 질문하기",
                    placeholder="예: 마지막으로 언제 먹였어요? / 기저귀 언제 갈았나요?",
                    label_visibility="collapsed"
                )
                col_q, col_h = st.columns([3, 1])
                with col_q:
                    ask_submitted = st.form_submit_button("❓ 질문하기", use_container_width=True)
                with col_h:
                    hint_submitted = st.form_submit_button("💡 힌트", use_container_width=True)
                
                if ask_submitted and question.strip():
                    with st.spinner("📱 부모님 답변 중..."):
                        answer = ask_baby_agent(
                            question.strip(),
                            api_key,
                            st.session_state.baby_details
                        )
                    st.session_state.qa_history.append({'question': question.strip(), 'answer': answer})
                    st.session_state.questions_asked += 1
                    st.rerun()
                
                if hint_submitted:
                    if not st.session_state.qa_history:
                        st.warning("먼저 질문을 해주세요!")
                    else:
                        with st.spinner("💡 단서 분석 중..."):
                            hint = get_hint_from_agent(st.session_state.qa_history, api_key)
                        st.session_state['last_hint'] = hint
                        st.rerun()
        else:
            st.info("💬 질문 횟수를 모두 사용했습니다. 아래에서 행동을 선택하세요!")
        
        # 힌트 표시
        if 'last_hint' in st.session_state and st.session_state.last_hint:
            st.markdown(f"""
            <div class="hint-box">
                <strong>💡 육아 전문가 힌트:</strong><br>
                {st.session_state.last_hint}
            </div>
            """, unsafe_allow_html=True)
        
        # 행동 선택
        st.markdown("---")
        st.markdown("### 🎯 어떻게 하시겠어요?")
        
        action_options = {a['label']: a['key'] for a in ACTIONS}
        selected_label = st.radio(
            "10가지 중 하나를 선택하세요:",
            options=list(action_options.keys()),
            label_visibility="collapsed"
        )
        
        if st.button("✅ 선택 확정!", type="primary", use_container_width=True):
            selected_key = action_options[selected_label]
            with st.spinner("🧠 게임마스터 판정 중..."):
                result = evaluate_choice(
                    selected_key,
                    st.session_state.correct_action,
                    st.session_state.secret_reason,
                    api_key
                )
            
            st.session_state.last_result = result
            st.session_state.game_over = True
            if result['is_correct']:
                st.session_state.score += 1
            st.rerun()
    
    # 결과 표시
    if st.session_state.game_over and st.session_state.last_result:
        result = st.session_state.last_result
        
        if result['is_correct']:
            st.markdown(f"""
            <div class="result-correct">
                <h2>🎉 정답!</h2>
                <p>{result['message']}</p>
            </div>
            """, unsafe_allow_html=True)
            st.balloons()
        else:
            st.markdown(f"""
            <div class="result-wrong">
                <h2>😓 아쉽네요!</h2>
                <p>{result['message']}</p>
            </div>
            """, unsafe_allow_html=True)
        
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            if st.button("🔄 다시 도전!", use_container_width=True, type="primary"):
                start_new_round()
                if 'last_hint' in st.session_state:
                    del st.session_state['last_hint']
                st.rerun()

elif not st.session_state.game_started:
    st.markdown("""
    <div style="text-align:center; padding: 40px; color: #aaa;">
        <div style="font-size: 4em;">🍼</div>
        <p style="font-size: 1.2em;">위의 버튼을 눌러 게임을 시작하세요!</p>
        <p style="font-size: 0.9em;">아기가 왜 우는지 맞춰보세요 😊</p>
    </div>
    """, unsafe_allow_html=True)
