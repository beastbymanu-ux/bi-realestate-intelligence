import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import json

st.set_page_config(
    page_title="Real Estate Intelligence Tracker",
    page_icon="🏡",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
  .main { background: #0D1117; color: #E6EDF3; }
  .block-container { padding: 1.5rem 2rem; }
  .kpi-card {
    background: #161B22; border: 1px solid #30363D;
    border-radius: 10px; padding: 18px 22px; text-align: center;
  }
  .kpi-value { font-size: 2.1rem; font-weight: 700; color: #58A6FF; }
  .kpi-label { font-size: 0.82rem; color: #8B949E; margin-top: 4px; }
  .kpi-delta-up { font-size: 0.85rem; color: #3FB950; margin-top: 2px; }
  .kpi-delta-down { font-size: 0.85rem; color: #F85149; margin-top: 2px; }
  .alert-card {
    background: #1A1F2B; border: 1px solid #F8514940;
    border-left: 4px solid #F85149;
    border-radius: 8px; padding: 14px 18px; margin-bottom: 10px;
  }
  .alert-title { font-size: 0.95rem; font-weight: 600; color: #FFFFFF; }
  .alert-sub { font-size: 0.82rem; color: #8B949E; margin-top: 4px; }
  .alert-badge {
    display: inline-block; background: #F85149;
    color: white; font-size: 0.8rem; font-weight: 700;
    padding: 2px 10px; border-radius: 20px; margin-left: 8px;
  }
  .section-title { font-size: 1.15rem; font-weight: 600; color: #FFFFFF; margin: 1rem 0 0.6rem; }
  .arch-block {
    background: #161B22; border: 1px solid #30363D;
    border-radius: 8px; padding: 16px 20px; margin-bottom: 10px;
  }
  .arch-title { font-size: 0.9rem; font-weight: 600; color: #58A6FF; }
  .arch-body { font-size: 0.82rem; color: #8B949E; margin-top: 4px; }
  .stTabs [data-baseweb="tab"] { color: #8B949E; }
  .stTabs [aria-selected="true"] { color: #58A6FF !important; border-bottom: 2px solid #58A6FF; }
</style>
""", unsafe_allow_html=True)


@st.cache_data
def load_data():
    with open("/app/data/demo_data.json") as f:
        return json.load(f)


data = load_data()
listings_df = pd.DataFrame(data["listings"])
alerts = data["alerts"]
price_history = data["price_history"]

st.markdown("""
<div style="display:flex;align-items:center;gap:12px;margin-bottom:1rem;">
  <span style="font-size:2rem;">&#127968;</span>
  <div>
    <span style="font-size:1.55rem;font-weight:700;color:#FFFFFF;">Real Estate Intelligence Tracker</span><br>
    <span style="font-size:0.85rem;color:#8B949E;">
      Property market intelligence platform &mdash; On-premise &middot; GDPR Compliant &middot; Madrid, Spain
    </span>
  </div>
</div>
""", unsafe_allow_html=True)

tab1, tab2, tab3, tab4 = st.tabs(["📊 Market Overview", "🔔 Price Alerts", "📈 Zone Comparison", "🔧 Architecture"])

# ── TAB 1: MARKET OVERVIEW ──────────────────────────────────────
with tab1:
    reduced = listings_df[listings_df["estado"] == "Precio reducido"]
    avg_price_m2 = int(listings_df["precio_m2"].mean())
    avg_days = int(listings_df["dias_mercado"].mean())

    c1, c2, c3, c4, c5 = st.columns(5)
    kpi_data = [
        (str(len(listings_df)), "Listings Tracked", "kpi-delta-up", "&#x25B2; +23 this week"),
        (str(len(alerts)), "Active Price Alerts", "kpi-delta-down", "&#x25BC; 3 portals monitored"),
        (f"{avg_price_m2:,} EUR", "Avg Price / m&#xB2;", "kpi-delta-down", "&#x25BC; -1.2% vs last month"),
        (str(len(reduced)), "Price Reductions", "kpi-delta-up", "&#x25B2; opportunities detected"),
        (f"{avg_days}d", "Avg Days on Market", "kpi-delta-down", "&#x25BC; +8d vs same period 2025"),
    ]
    for col, (val, label, cls, delta) in zip([c1, c2, c3, c4, c5], kpi_data):
        with col:
            st.markdown(
                f'<div class="kpi-card"><div class="kpi-value">{val}</div>'
                f'<div class="kpi-label">{label}</div>'
                f'<div class="{cls}">{delta}</div></div>',
                unsafe_allow_html=True
            )

    st.markdown("<div style='height:1.2rem'></div>", unsafe_allow_html=True)
    col_left, col_right = st.columns([3, 2])

    with col_left:
        st.markdown('<div class="section-title">Avg Price EUR/m&#xB2; by Zone</div>', unsafe_allow_html=True)
        zone_avg = listings_df.groupby("zone")["precio_m2"].mean().sort_values(ascending=True).reset_index()
        zone_avg.columns = ["Zone", "EURm2"]
        fig_bar = go.Figure(go.Bar(
            x=zone_avg["EURm2"].round(0),
            y=zone_avg["Zone"],
            orientation="h",
            marker=dict(color=zone_avg["EURm2"], colorscale="Blues", showscale=False),
            text=[f"{v:,.0f} EUR/m2" for v in zone_avg["EURm2"]],
            textposition="outside",
            textfont=dict(color="#E6EDF3", size=11)
        ))
        fig_bar.update_layout(
            height=320, margin=dict(l=0, r=80, t=10, b=10),
            paper_bgcolor="#161B22", plot_bgcolor="#161B22",
            xaxis=dict(showgrid=True, gridcolor="#21262D", color="#8B949E", showticklabels=False),
            yaxis=dict(color="#8B949E", tickfont=dict(size=12))
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    with col_right:
        st.markdown('<div class="section-title">Listings by Portal</div>', unsafe_allow_html=True)
        portal_counts = listings_df["portal"].value_counts().reset_index()
        portal_counts.columns = ["Portal", "Count"]
        fig_pie = go.Figure(go.Pie(
            labels=portal_counts["Portal"],
            values=portal_counts["Count"],
            hole=0.55,
            marker=dict(colors=["#58A6FF", "#3FB950", "#F0883E"]),
            textfont=dict(color="#FFFFFF", size=12)
        ))
        fig_pie.update_layout(
            height=180, margin=dict(l=0, r=0, t=10, b=0),
            paper_bgcolor="#161B22", plot_bgcolor="#161B22",
            legend=dict(font=dict(color="#8B949E"), orientation="h")
        )
        st.plotly_chart(fig_pie, use_container_width=True)

        st.markdown('<div class="section-title">Avg Price by Property Type</div>', unsafe_allow_html=True)
        tipo_avg = listings_df.groupby("tipologia")["precio_m2"].mean().round(0).reset_index()
        tipo_avg.columns = ["Type", "EURm2"]
        fig_tipo = go.Figure(go.Bar(
            x=tipo_avg["Type"], y=tipo_avg["EURm2"],
            marker_color="#58A6FF",
            text=[f"{v:,.0f}" for v in tipo_avg["EURm2"]],
            textposition="outside", textfont=dict(color="#E6EDF3", size=10)
        ))
        fig_tipo.update_layout(
            height=160, margin=dict(l=0, r=0, t=10, b=10),
            paper_bgcolor="#161B22", plot_bgcolor="#161B22",
            xaxis=dict(color="#8B949E", tickfont=dict(size=11)),
            yaxis=dict(showgrid=True, gridcolor="#21262D", color="#8B949E", showticklabels=False)
        )
        st.plotly_chart(fig_tipo, use_container_width=True)

# ── TAB 2: PRICE ALERTS ─────────────────────────────────────────
with tab2:
    st.markdown('<div class="section-title">Price Drop Alerts — Last 72 Hours</div>', unsafe_allow_html=True)
    st.markdown(
        '<span style="font-size:0.82rem;color:#8B949E;">'
        'Threshold: drop &gt;5% detected within a 48h sliding window</span>',
        unsafe_allow_html=True
    )

    total_diff = sum(a["precio_anterior"] - a["precio_actual"] for a in alerts)
    avg_drop = sum(a["variacion_pct"] for a in alerts) / len(alerts)

    col_a1, col_a2, col_a3 = st.columns(3)
    with col_a1:
        st.markdown(
            f'<div class="kpi-card"><div class="kpi-value">{len(alerts)}</div>'
            f'<div class="kpi-label">Alerts in 72h</div></div>',
            unsafe_allow_html=True
        )
    with col_a2:
        st.markdown(
            f'<div class="kpi-card"><div class="kpi-value" style="color:#F85149">{avg_drop:.1f}%</div>'
            f'<div class="kpi-label">Avg Drop Detected</div></div>',
            unsafe_allow_html=True
        )
    with col_a3:
        st.markdown(
            f'<div class="kpi-card"><div class="kpi-value" style="color:#3FB950">{total_diff:,} EUR</div>'
            f'<div class="kpi-label">Total Price Differential</div></div>',
            unsafe_allow_html=True
        )

    st.markdown("<div style='height:0.8rem'></div>", unsafe_allow_html=True)

    for a in alerts:
        variacion = a["variacion_pct"]
        ref = a["ref"]
        desc = a["descripcion"]
        zone = a["zone"]
        p_ant = a["precio_anterior"]
        p_act = a["precio_actual"]
        portal = a["portal"]
        detected = a["detectado"]
        st.markdown(
            f'<div class="alert-card">'
            f'<div class="alert-title">{ref} &mdash; {desc} &middot; {zone}'
            f'<span class="alert-badge">{variacion:.1f}%</span></div>'
            f'<div class="alert-sub">'
            f'{p_ant:,} EUR &rarr; <strong style="color:#F85149">{p_act:,} EUR</strong>'
            f' &nbsp;|&nbsp; Portal: {portal}'
            f' &nbsp;|&nbsp; Detected: {detected}'
            f'</div></div>',
            unsafe_allow_html=True
        )

    st.markdown('<div class="section-title">Alerts by Zone (72h)</div>', unsafe_allow_html=True)
    zone_alerts = {}
    for a in alerts:
        zone_alerts[a["zone"]] = zone_alerts.get(a["zone"], 0) + 1
    fig_alerts = go.Figure(go.Bar(
        x=list(zone_alerts.keys()),
        y=list(zone_alerts.values()),
        marker_color="#F85149",
        text=list(zone_alerts.values()),
        textposition="outside",
        textfont=dict(color="#E6EDF3")
    ))
    fig_alerts.update_layout(
        height=200, margin=dict(l=0, r=0, t=10, b=10),
        paper_bgcolor="#161B22", plot_bgcolor="#161B22",
        xaxis=dict(color="#8B949E"), yaxis=dict(showgrid=True, gridcolor="#21262D", color="#8B949E")
    )
    st.plotly_chart(fig_alerts, use_container_width=True)

# ── TAB 3: ZONE COMPARISON ──────────────────────────────────────
with tab3:
    st.markdown('<div class="section-title">EUR/m&#xB2; Price Trend &mdash; Last 90 Days</div>', unsafe_allow_html=True)

    selected_zones = st.multiselect(
        "Select zones:",
        options=list(price_history.keys()),
        default=["Salamanca", "Chamberí", "Retiro", "Carabanchel"],
        label_visibility="collapsed"
    )

    palette = ["#58A6FF", "#3FB950", "#F0883E", "#FF7B72", "#A371F7", "#79C0FF", "#56D364", "#FFA657"]
    fig_trend = go.Figure()
    for i, zone in enumerate(selected_zones):
        hist = price_history.get(zone, [])
        if hist:
            dates = [h["date"] for h in hist]
            prices = [h["precio_m2"] for h in hist]
            fig_trend.add_trace(go.Scatter(
                x=dates, y=prices, name=zone,
                line=dict(color=palette[i % len(palette)], width=2),
                mode="lines"
            ))
    fig_trend.update_layout(
        height=350, margin=dict(l=0, r=0, t=10, b=10),
        paper_bgcolor="#161B22", plot_bgcolor="#161B22",
        xaxis=dict(color="#8B949E", gridcolor="#21262D", tickangle=-30, tickfont=dict(size=10)),
        yaxis=dict(color="#8B949E", gridcolor="#21262D", ticksuffix=" EUR"),
        legend=dict(font=dict(color="#8B949E"), orientation="h", yanchor="bottom", y=1.02)
    )
    st.plotly_chart(fig_trend, use_container_width=True)

    st.markdown('<div class="section-title">Zone Comparison Table — 90-Day Average</div>', unsafe_allow_html=True)
    zone_stats = listings_df.groupby("zone").agg(
        listings=("id", "count"),
        avg_price_m2=("precio_m2", "mean"),
        avg_price=("precio", "mean"),
        avg_m2=("m2", "mean"),
        avg_days=("dias_mercado", "mean")
    ).reset_index()
    zone_stats.columns = ["Zone", "Listings", "EUR/m2", "Avg Price", "Avg m2", "Days on Market"]
    for col in ["EUR/m2", "Avg Price", "Avg m2", "Days on Market"]:
        zone_stats[col] = zone_stats[col].round(0).astype(int)
    zone_stats = zone_stats.sort_values("EUR/m2", ascending=False)
    st.dataframe(zone_stats, use_container_width=True, hide_index=True)

# ── TAB 4: ARCHITECTURE ─────────────────────────────────────────
with tab4:
    st.markdown('<div class="section-title">System Architecture</div>', unsafe_allow_html=True)
    col_l, col_r = st.columns(2)

    left_items = [
        ("Scrapy 2.11 + Playwright",
         "Spiders for JS-rendered portals. Intelligent rate limiting, User-Agent rotation, "
         "auto-retry on 429/503 responses. Playwright handles dynamic page loading."),
        ("SQLAlchemy 2.0 + PostgreSQL",
         "Tables: listings, price_history, alerts, zones. Composite indexes on (ref, portal, date) "
         "for fast sliding-window price queries."),
        ("APScheduler",
         "Jobs: scraping every 6h, morning alert digest at 08:00, weekly stale-listing cleanup."),
        ("Redis",
         "Last-known price cache per listing (TTL 24h). Deduplication via composite hash (ref + portal). "
         "Prevents duplicate DB inserts across scraping runs."),
    ]
    right_items = [
        ("Price Alert Engine",
         "48h sliding window. Configurable threshold (default -5%). Compares current price "
         "vs. T-48h snapshot per listing. Fires webhook to Witei CRM on trigger."),
        ("Streamlit Dashboard",
         "4 tabs: Market KPIs, Alert Log, Zone Comparison, Architecture. "
         "Live data via SQLAlchemy. Plotly charts for time-series and distribution analysis."),
        ("Docker Compose",
         "One container per service: scraper, scheduler, dashboard, Redis, PostgreSQL. "
         "Auto-restart, persistent volumes for data and logs."),
        ("GDPR Compliance",
         "Zero cloud. Data stored on client VPS only. No telemetry. "
         "GPG-encrypted local backups. Configurable log retention policy."),
    ]

    with col_l:
        for title, desc in left_items:
            st.markdown(
                f'<div class="arch-block"><div class="arch-title">{title}</div>'
                f'<div class="arch-body">{desc}</div></div>',
                unsafe_allow_html=True
            )
    with col_r:
        for title, desc in right_items:
            st.markdown(
                f'<div class="arch-block"><div class="arch-title">{title}</div>'
                f'<div class="arch-body">{desc}</div></div>',
                unsafe_allow_html=True
            )

    st.markdown("""
    <div style="background:#161B22;border:1px solid #30363D;border-radius:8px;
         padding:16px 20px;font-family:monospace;font-size:0.82rem;color:#8B949E;margin-top:1rem;">
    [Scrapy + Playwright] ──&gt; [PostgreSQL: listings, price_history]<br>
    &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&gt; [Redis: price cache + dedup hash]<br>
    [PostgreSQL] ──&gt; [Alert Engine: sliding window 48h / threshold -5%]<br>
    &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&gt; [Witei CRM webhook]<br>
    &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&gt; [Streamlit Dashboard :8507]<br>
    [APScheduler] ──&gt; scraping_job (every 6h) + alert_digest (08:00 daily)<br>
    [Docker Compose] ──&gt; orchestrates all services on-premise
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)
    cm1, cm2, cm3 = st.columns(3)
    for col, (val, label) in zip([cm1, cm2, cm3], [
        ("120", "Listings in demo"),
        ("8", "Madrid zones tracked"),
        ("3", "Portals integrated")
    ]):
        with col:
            st.markdown(
                f'<div class="kpi-card"><div class="kpi-value">{val}</div>'
                f'<div class="kpi-label">{label}</div></div>',
                unsafe_allow_html=True
            )
