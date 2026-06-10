import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta

st.set_page_config(page_title="국내 주식 대시보드", page_icon="📈", layout="wide")

STOCKS = {
    "삼성전자": "005930.KS",
    "SK하이닉스": "000660.KS",
    "LG에너지솔루션": "373220.KS",
    "삼성바이오로직스": "207940.KS",
    "현대차": "005380.KS",
    "POSCO홀딩스": "005490.KS",
    "카카오": "035720.KS",
    "NAVER": "035420.KS",
    "셀트리온": "068270.KS",
    "기아": "000270.KS",
}

st.title("📈 국내 주식 대시보드")
st.markdown("---")

# 사이드바 설정
with st.sidebar:
    st.header("⚙️ 설정")
    selected_stocks = st.multiselect(
        "종목 선택",
        options=list(STOCKS.keys()),
        default=list(STOCKS.keys())[:5],
    )
    period_options = {"1개월": "1mo", "3개월": "3mo", "6개월": "6mo", "1년": "1y", "2년": "2y"}
    selected_period_label = st.selectbox("기간 선택", list(period_options.keys()), index=2)
    selected_period = period_options[selected_period_label]
    st.markdown("---")
    st.caption("데이터 출처: Yahoo Finance (yfinance)")


@st.cache_data(ttl=300)
def fetch_stock_data(ticker, period):
    stock = yf.Ticker(ticker)
    hist = stock.history(period=period)
    info = stock.info
    return hist, info


def get_change_color(value):
    if value > 0:
        return "🔴"
    elif value < 0:
        return "🔵"
    return "⬜"


if not selected_stocks:
    st.warning("사이드바에서 종목을 선택해주세요.")
    st.stop()

# 현재가 요약 카드
st.subheader("📊 종목 현황")
with st.spinner("데이터를 불러오는 중..."):
    summary_data = []
    stock_histories = {}

    for name in selected_stocks:
        ticker = STOCKS[name]
        hist, info = fetch_stock_data(ticker, selected_period)
        if hist.empty:
            continue
        stock_histories[name] = hist
        current_price = hist["Close"].iloc[-1]
        prev_price = hist["Close"].iloc[-2] if len(hist) > 1 else current_price
        change = current_price - prev_price
        change_pct = (change / prev_price) * 100
        high_52w = hist["High"].max()
        low_52w = hist["Low"].min()
        avg_volume = hist["Volume"].mean()

        summary_data.append({
            "종목명": name,
            "현재가": f"{current_price:,.0f}원",
            "전일대비": f"{get_change_color(change)} {change:+,.0f}원",
            "등락률": f"{change_pct:+.2f}%",
            "기간 최고": f"{high_52w:,.0f}원",
            "기간 최저": f"{low_52w:,.0f}원",
            "평균 거래량": f"{avg_volume:,.0f}",
            "_change_pct": change_pct,
        })

cols = st.columns(min(len(summary_data), 5))
for i, data in enumerate(summary_data):
    col = cols[i % len(cols)]
    with col:
        pct = data["_change_pct"]
        color = "#ff4b4b" if pct > 0 else "#4b9eff" if pct < 0 else "#888"
        st.metric(
            label=data["종목명"],
            value=data["현재가"],
            delta=f"{pct:+.2f}%",
        )

st.markdown("---")

# 요약 테이블
st.subheader("📋 상세 정보")
display_df = pd.DataFrame([
    {k: v for k, v in d.items() if k != "_change_pct"} for d in summary_data
])
st.dataframe(display_df, use_container_width=True, hide_index=True)

st.markdown("---")

# 주가 차트
st.subheader("📉 주가 추이 비교 (종가 기준)")

tab1, tab2, tab3 = st.tabs(["📈 종가 추이", "🕯 캔들 차트", "📊 거래량"])

with tab1:
    fig = go.Figure()
    for name, hist in stock_histories.items():
        if hist.empty:
            continue
        normalized = (hist["Close"] / hist["Close"].iloc[0]) * 100
        fig.add_trace(go.Scatter(
            x=hist.index,
            y=normalized,
            name=name,
            mode="lines",
            hovertemplate=f"<b>{name}</b><br>날짜: %{{x|%Y-%m-%d}}<br>지수: %{{y:.1f}}<extra></extra>",
        ))
    fig.update_layout(
        title=f"종가 정규화 추이 (기준일=100, {selected_period_label})",
        xaxis_title="날짜",
        yaxis_title="정규화 지수",
        hovermode="x unified",
        height=500,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    st.plotly_chart(fig, use_container_width=True)

with tab2:
    candle_stock = st.selectbox("종목 선택 (캔들 차트)", list(stock_histories.keys()))
    if candle_stock and candle_stock in stock_histories:
        hist = stock_histories[candle_stock]
        fig2 = go.Figure(data=[go.Candlestick(
            x=hist.index,
            open=hist["Open"],
            high=hist["High"],
            low=hist["Low"],
            close=hist["Close"],
            name=candle_stock,
            increasing_line_color="#ff4b4b",
            decreasing_line_color="#4b9eff",
        )])
        fig2.update_layout(
            title=f"{candle_stock} 캔들 차트",
            xaxis_title="날짜",
            yaxis_title="가격 (원)",
            height=500,
            xaxis_rangeslider_visible=False,
        )
        st.plotly_chart(fig2, use_container_width=True)

with tab3:
    fig3 = go.Figure()
    for name, hist in stock_histories.items():
        if hist.empty:
            continue
        fig3.add_trace(go.Bar(
            x=hist.index,
            y=hist["Volume"],
            name=name,
            opacity=0.7,
        ))
    fig3.update_layout(
        title=f"거래량 ({selected_period_label})",
        xaxis_title="날짜",
        yaxis_title="거래량",
        barmode="group",
        height=500,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    st.plotly_chart(fig3, use_container_width=True)

st.markdown("---")

# 수익률 히트맵
st.subheader("🌡️ 수익률 히트맵")
returns_data = {}
for name, hist in stock_histories.items():
    if len(hist) < 2:
        continue
    monthly = hist["Close"].resample("ME").last().pct_change().dropna() * 100
    returns_data[name] = monthly

if returns_data:
    returns_df = pd.DataFrame(returns_data).T
    returns_df.columns = [c.strftime("%Y-%m") for c in returns_df.columns]
    fig4 = px.imshow(
        returns_df,
        color_continuous_scale=["#4b9eff", "white", "#ff4b4b"],
        color_continuous_midpoint=0,
        aspect="auto",
        title="월별 수익률 히트맵 (%)",
        text_auto=".1f",
    )
    fig4.update_layout(height=max(300, len(returns_data) * 50))
    st.plotly_chart(fig4, use_container_width=True)

st.markdown("---")
st.caption(f"마지막 업데이트: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | 데이터는 5분마다 갱신됩니다.")
