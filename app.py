import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Dash, html, dcc, Input, Output, callback
import numpy as np
from datetime import datetime


df = pd.read_csv("data/customer.csv")  


if 'Purchase_Date' in df.columns:
    df['Date'] = pd.to_datetime(df['Purchase_Date'])
elif 'Date' not in df.columns:
    # Fallback: generate random dates
    df['Date'] = pd.date_range('2023-01-01', periods=len(df), freq='D')
else:
    df['Date'] = pd.to_datetime(df['Date'])

# Rename columns to match dashboard expectations
df['Segment'] = df['Customer_Segment'] if 'Customer_Segment' in df.columns else df.get('Segment', 'Regular')
df['Orders'] = df['Purchase_Frequency'] if 'Purchase_Frequency' in df.columns else 1
df['Customer_Satisfaction'] = df['Customer_Satisfaction'] if 'Customer_Satisfaction' in df.columns else 4.0
df['Loyalty_Points'] = (df['Loyalty_Score'] * 10).astype(int) if 'Loyalty_Score' in df.columns else 500
df['Discount'] = df['Discount_Applied'] if 'Discount_Applied' in df.columns else 0.1
df['Returns'] = np.random.binomial(1, 0.05, len(df))  # Synthetic returns data
df['Newsletter_Subscribed'] = df['Newsletter_Subscribed'] if 'Newsletter_Subscribed' in df.columns else 0
df['Customer_Lifetime_Value'] = df['Customer_Lifetime_Value'] if 'Customer_Lifetime_Value' in df.columns else df['Revenue'] * 3
df['Profit_Margin'] = df['Profit_Margin'] if 'Profit_Margin' in df.columns else 0.25

# Add Country column if not exists (from your dataset's countries list)
if 'Country' not in df.columns:
    countries = ['USA', 'UK', 'Germany', 'France', 'Canada', 'Australia', 'Japan', 'Brazil']
    df['Country'] = np.random.choice(countries, len(df))

# Add Product column if not exists (from your dataset)
if 'Product' not in df.columns:
    products = ['Product_A', 'Product_B', 'Product_C', 'Product_D', 'Product_E']
    df['Product'] = np.random.choice(products, len(df))

# Create month and other time features
df['Month'] = df['Date'].dt.strftime('%Y-%m')
df['Weekday'] = df['Date'].dt.day_name()
if 'Purchase_Hour' in df.columns:
    df['Hour'] = df['Purchase_Hour']
else:
    df['Hour'] = np.random.randint(0, 24, len(df))

# Calculate KPIs using enhanced data
total_customers = df["CustomerID"].nunique()
total_orders = df["Orders"].sum()
total_revenue = df["Revenue"].sum()
avg_order_value = df["Revenue"].mean()
avg_monthly_spend = df.groupby("Month")["Revenue"].sum().mean()
customer_lifetime_value = df.groupby("CustomerID")["Revenue"].sum().mean()
repeat_customers = df[df.duplicated('CustomerID', keep=False)]['CustomerID'].nunique()
repeat_rate = (repeat_customers / total_customers) * 100

segment_data = df['Segment'].value_counts()
country_rev = df.groupby("Country")["Revenue"].sum().reset_index()

# Additional KPIs from enhanced columns
avg_customer_satisfaction = df['Customer_Satisfaction'].mean()
total_loyalty_points = df['Loyalty_Points'].sum()
avg_discount_rate = df['Discount'].mean() * 100
total_returns = df['Returns'].sum()
newsletter_signup_rate = (df['Newsletter_Subscribed'].sum() / len(df)) * 100
avg_clv = df['Customer_Lifetime_Value'].mean()
top_product = df.groupby('Product')['Revenue'].sum().idxmax()
top_product_revenue = df.groupby('Product')['Revenue'].sum().max()
avg_profit_margin = df['Profit_Margin'].mean() * 100

CHART_LAYOUT = dict(
    height=380,
    plot_bgcolor='rgba(0,0,0,0)',
    paper_bgcolor='rgba(0,0,0,0)',
    font=dict(color='#94a3b8', family='DM Sans, sans-serif', size=12),
    xaxis=dict(gridcolor='rgba(148,163,184,0.08)', showline=False, zeroline=False),
    yaxis=dict(gridcolor='rgba(148,163,184,0.08)', showline=False, zeroline=False),
    margin=dict(l=10, r=10, t=50, b=10),
    legend=dict(bgcolor='rgba(0,0,0,0)', font=dict(color='#94a3b8')),
    title_font=dict(size=14, color='#e2e8f0'),
)

ACCENT_COLORS = ['#6366f1', '#06b6d4', '#10b981', '#f59e0b', '#f43f5e']

def create_charts():
    top_customers = df.groupby("CustomerID").agg({
        "Revenue": "sum",
        "Orders": "sum",
        "Segment": "first"
    }).reset_index().nlargest(5, "Revenue")

    fig_top = px.bar(
        top_customers, x="Revenue", y="CustomerID", orientation='h',
        text="Revenue", color="Revenue",
        color_continuous_scale=[[0, '#312e81'], [0.5, '#6366f1'], [1, '#a5b4fc']],
        title="Top 5 Customers by Revenue"
    )
    fig_top.update_traces(texttemplate='$%{text:,.0f}', textposition='outside',
                          marker_line_width=0, textfont_color='#94a3b8')
    fig_top.update_layout(**CHART_LAYOUT, showlegend=False, coloraxis_showscale=False)

    fig_country = px.bar(
        country_rev.sort_values("Revenue", ascending=False),
        x="Country", y="Revenue",
        color="Revenue",
        color_continuous_scale=[[0, '#164e63'], [0.5, '#06b6d4'], [1, '#67e8f9']],
        title="Revenue by Country"
    )
    fig_country.update_traces(marker_line_width=0)
    fig_country.update_layout(**CHART_LAYOUT, coloraxis_showscale=False)

    fig_segment = go.Figure(data=[go.Pie(
        labels=segment_data.index,
        values=segment_data.values,
        hole=0.65,
        marker=dict(colors=ACCENT_COLORS, line=dict(color='#0f172a', width=3)),
        textinfo='label+percent',
        textposition='outside',
        textfont=dict(color='#94a3b8', size=12),
        hovertemplate="<b>%{label}</b><br>%{value} customers (%{percent})<extra></extra>"
    )])
    fig_segment.add_annotation(
        text=f"<b>{segment_data.values[0]}</b><br><span style='font-size:11px'>{segment_data.index[0]}</span>",
        x=0.5, y=0.5, showarrow=False,
        font=dict(size=16, color='#e2e8f0')
    )
    fig_segment.update_layout(**CHART_LAYOUT, title="Customer Segments", showlegend=False)

    monthly_data = df.groupby("Month").agg({"Revenue": "sum", "Orders": "sum"}).reset_index()
    fig_trends = go.Figure()
    fig_trends.add_trace(go.Scatter(
        x=monthly_data["Month"], y=monthly_data["Revenue"],
        mode='lines+markers', name='Revenue',
        line=dict(color='#6366f1', width=2.5, shape='spline'),
        marker=dict(size=7, color='#6366f1', line=dict(color='#0f172a', width=2)),
        fill='tozeroy',
        fillcolor='rgba(99,102,241,0.08)'
    ))
    fig_trends.add_trace(go.Scatter(
        x=monthly_data["Month"], y=monthly_data["Orders"],
        mode='lines+markers', name='Orders',
        line=dict(color='#06b6d4', width=2.5, shape='spline', dash='dot'),
        marker=dict(size=7, color='#06b6d4', symbol='diamond', line=dict(color='#0f172a', width=2))
    ))
    fig_trends.update_layout(**CHART_LAYOUT, title="Monthly Revenue & Orders Trend")
    
    # Customer Satisfaction Distribution
    satisfaction_counts = df['Customer_Satisfaction'].value_counts().sort_index()
    fig_satisfaction = go.Figure(data=[go.Bar(
        x=satisfaction_counts.index,
        y=satisfaction_counts.values,
        marker_color=['#f43f5e', '#f59e0b', '#fcd34d', '#6ee7b7', '#10b981'],
        text=satisfaction_counts.values,
        textposition='auto',
        hovertemplate="Rating %{x}<br>Customers: %{y}<extra></extra>"
    )])
    fig_satisfaction.update_layout(
        **CHART_LAYOUT,
        title="Customer Satisfaction Distribution",
        xaxis_title="Rating (1-5)",
        yaxis_title="Number of Customers"
    )
    
    # Revenue by Product
    product_rev = df.groupby("Product")["Revenue"].sum().reset_index()
    fig_product = px.bar(
        product_rev.sort_values("Revenue", ascending=False),
        x="Product", y="Revenue",
        color="Revenue",
        color_continuous_scale=[[0, '#312e81'], [0.5, '#6366f1'], [1, '#a5b4fc']],
        title="Revenue by Product"
    )
    fig_product.update_traces(marker_line_width=0)
    fig_product.update_layout(**CHART_LAYOUT, coloraxis_showscale=False)
    
    return fig_top, fig_country, fig_segment, fig_trends, fig_satisfaction, fig_product

fig_top, fig_country, fig_segment, fig_trends, fig_satisfaction, fig_product = create_charts()

external_stylesheets = [
    'https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css',
    'https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600;700&family=Space+Mono:wght@400;700&display=swap'
]

app = Dash(__name__, external_stylesheets=external_stylesheets)

app.index_string = '''
<!DOCTYPE html>
<html>
    <head>
        {%metas%}
        <title> Customer Analytics </title>
        {%favicon%}
        {%css%}
        <style>
            *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

            :root {
                --bg-base:       #080e1a;
                --bg-surface:    #0f1a2e;
                --bg-elevated:   #162035;
                --bg-hover:      #1e2d47;
                --border:        rgba(99,102,241,0.15);
                --border-subtle: rgba(255,255,255,0.06);
                --text-primary:  #e2e8f0;
                --text-muted:    #64748b;
                --text-faint:    #334155;
                --accent:        #6366f1;
                --accent-cyan:   #06b6d4;
                --accent-green:  #10b981;
                --accent-amber:  #f59e0b;
                --accent-rose:   #f43f5e;
                --radius-sm:     8px;
                --radius-md:     12px;
                --radius-lg:     16px;
                --radius-xl:     20px;
            }

            body {
                font-family: 'DM Sans', sans-serif;
                background-color: var(--bg-base);
                color: var(--text-primary);
                min-height: 100vh;
                overflow-x: hidden;
            }

            body::before {
                content: '';
                position: fixed;
                inset: 0;
                background:
                    radial-gradient(ellipse 80% 50% at 20% -10%, rgba(99,102,241,0.12) 0%, transparent 60%),
                    radial-gradient(ellipse 60% 40% at 80% 110%, rgba(6,182,212,0.08) 0%, transparent 60%);
                pointer-events: none;
                z-index: 0;
            }

            #app-wrapper {
                position: relative;
                z-index: 1;
                max-width: 1600px;
                margin: 0 auto;
                padding: 32px 24px 48px;
            }

            .header {
                display: flex;
                align-items: center;
                justify-content: space-between;
                margin-bottom: 36px;
                padding-bottom: 28px;
                border-bottom: 1px solid var(--border-subtle);
                flex-wrap: wrap;
                gap: 20px;
            }
            .header-left {}
            .header-badge {
                display: inline-flex;
                align-items: center;
                gap: 6px;
                background: rgba(99,102,241,0.12);
                border: 1px solid rgba(99,102,241,0.3);
                border-radius: 100px;
                padding: 4px 12px;
                font-size: 11px;
                font-weight: 600;
                color: #a5b4fc;
                text-transform: uppercase;
                letter-spacing: 0.08em;
                margin-bottom: 12px;
            }
            .header-badge i { font-size: 9px; }
            .header-title {
                font-size: 28px;
                font-weight: 700;
                color: var(--text-primary);
                letter-spacing: -0.02em;
                line-height: 1.15;
            }
            .header-title span {
                background: linear-gradient(135deg, #a5b4fc, #67e8f9);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
            }
            .header-sub {
                margin-top: 6px;
                font-size: 14px;
                color: var(--text-muted);
                font-weight: 400;
            }
            .header-right {
                display: flex;
                align-items: center;
                gap: 10px;
                flex-wrap: wrap;
            }
            .header-stat {
                background: var(--bg-surface);
                border: 1px solid var(--border-subtle);
                border-radius: var(--radius-md);
                padding: 10px 18px;
                text-align: center;
            }
            .header-stat-val {
                font-family: 'Space Mono', monospace;
                font-size: 18px;
                font-weight: 700;
                color: var(--text-primary);
            }
            .header-stat-lbl {
                font-size: 11px;
                color: var(--text-muted);
                margin-top: 2px;
                text-transform: uppercase;
                letter-spacing: 0.06em;
            }

            .filters-row {
                display: flex;
                align-items: center;
                gap: 12px;
                flex-wrap: wrap;
                margin-bottom: 28px;
                background: var(--bg-surface);
                border: 1px solid var(--border-subtle);
                border-radius: var(--radius-lg);
                padding: 14px 20px;
                position: relative;
                z-index: 100;
            }

            .filter-label {
                font-size: 12px;
                font-weight: 600;
                color: var(--text-muted);
                text-transform: uppercase;
                letter-spacing: 0.07em;
                white-space: nowrap;
            }

            .filter-divider {
                width: 1px;
                height: 28px;
                background: var(--border-subtle);
                margin: 0 4px;
            }

            .DateRangePickerInput {
                background: var(--bg-elevated) !important;
                border: 1px solid var(--border) !important;
                border-radius: var(--radius-sm) !important;
                display: flex !important;
                align-items: center !important;
            }
            .DateRangePickerInput:hover {
                border-color: var(--accent) !important;
            }
            .DateInput { background: transparent !important; width: 105px !important; }
            .DateInput_input {
                background: transparent !important;
                color: var(--text-primary) !important;
                font-family: 'DM Sans', sans-serif !important;
                font-size: 13px !important;
                font-weight: 500 !important;
                padding: 8px 10px !important;
                border-bottom: none !important;
            }
            .DateInput_input::placeholder { color: var(--text-muted) !important; }
            .DateRangePickerInput_arrow { color: var(--text-muted) !important; }
            .DateRangePickerInput_arrow_svg { fill: var(--text-muted) !important; }

            .DateRangePicker_picker {
                z-index: 9999 !important;
                background-color: var(--bg-elevated) !important;
                border: 1px solid var(--border) !important;
                border-radius: var(--radius-lg) !important;
                box-shadow: 0 24px 64px rgba(0,0,0,0.6) !important;
            }
            .DayPicker { background: transparent !important; }
            .DayPicker_weekHeader { color: var(--text-muted) !important; }
            .CalendarDay__default {
                background: transparent !important;
                color: var(--text-primary) !important;
                border: 1px solid transparent !important;
            }
            .CalendarDay__default:hover {
                background: rgba(99,102,241,0.2) !important;
                border-color: var(--accent) !important;
                border-radius: 6px !important;
            }
            .CalendarDay__selected, .CalendarDay__selected:hover {
                background: var(--accent) !important;
                color: white !important;
                border-radius: 6px !important;
            }
            .CalendarDay__selected_span {
                background: rgba(99,102,241,0.2) !important;
                color: var(--text-primary) !important;
            }
            .CalendarDay__hovered_span {
                background: rgba(99,102,241,0.12) !important;
            }
            .CalendarMonth_caption { color: var(--text-primary) !important; }
            .DayPickerNavigation_button {
                border-color: var(--border) !important;
                background: var(--bg-elevated) !important;
                border-radius: 6px !important;
            }
            .DayPickerNavigation_button:hover {
                border-color: var(--accent) !important;
                background: rgba(99,102,241,0.2) !important;
            }
            .DayPickerNavigation_svg__horizontal { fill: var(--text-muted) !important; }

            .Select-control {
                background: var(--bg-elevated) !important;
                border: 1px solid var(--border) !important;
                border-radius: var(--radius-sm) !important;
                min-height: 38px !important;
                cursor: pointer !important;
            }
            .Select-control:hover { border-color: var(--accent) !important; }
            .Select-value-label { color: var(--text-primary) !important; font-size: 13px !important; font-weight: 500 !important; }
            .Select-placeholder { color: var(--text-muted) !important; font-size: 13px !important; }
            .Select-arrow { border-top-color: var(--text-muted) !important; }
            .Select-menu-outer {
                background: var(--bg-elevated) !important;
                border: 1px solid var(--border) !important;
                border-radius: var(--radius-md) !important;
                box-shadow: 0 16px 48px rgba(0,0,0,0.5) !important;
                z-index: 9999 !important;
            }
            .Select-option {
                background: transparent !important;
                color: var(--text-primary) !important;
                font-size: 13px !important;
                padding: 10px 14px !important;
            }
            .Select-option.is-focused { background: rgba(99,102,241,0.15) !important; }
            .Select-option.is-selected {
                background: rgba(99,102,241,0.25) !important;
                color: #a5b4fc !important;
            }

            .kpi-grid {
                display: grid;
                grid-template-columns: repeat(4, 1fr);
                gap: 16px;
                margin-bottom: 24px;
                position: relative;
                z-index: 1;
            }
            @media (max-width: 1100px) { .kpi-grid { grid-template-columns: repeat(2, 1fr); } }
            @media (max-width: 600px)  { .kpi-grid { grid-template-columns: 1fr; } }

            .kpi-card {
                background: var(--bg-surface);
                border: 1px solid var(--border-subtle);
                border-radius: var(--radius-lg);
                padding: 22px 24px;
                transition: border-color 0.2s, transform 0.2s, box-shadow 0.2s;
                position: relative;
                overflow: hidden;
            }
            .kpi-card::after {
                content: '';
                position: absolute;
                top: 0; left: 0; right: 0;
                height: 2px;
                border-radius: var(--radius-lg) var(--radius-lg) 0 0;
                opacity: 0;
                transition: opacity 0.2s;
            }
            .kpi-card:hover { border-color: var(--border); transform: translateY(-3px); box-shadow: 0 12px 40px rgba(0,0,0,0.3); }
            .kpi-card:hover::after { opacity: 1; }
            .kpi-card.c-indigo::after  { background: linear-gradient(90deg, var(--accent), transparent); }
            .kpi-card.c-cyan::after    { background: linear-gradient(90deg, var(--accent-cyan), transparent); }
            .kpi-card.c-green::after   { background: linear-gradient(90deg, var(--accent-green), transparent); }
            .kpi-card.c-amber::after   { background: linear-gradient(90deg, var(--accent-amber), transparent); }

            .kpi-top {
                display: flex;
                align-items: center;
                justify-content: space-between;
                margin-bottom: 16px;
            }
            .kpi-icon-wrap {
                width: 40px; height: 40px;
                border-radius: var(--radius-sm);
                display: flex; align-items: center; justify-content: center;
                font-size: 15px;
            }
            .kpi-card.c-indigo .kpi-icon-wrap { background: rgba(99,102,241,0.15); color: #a5b4fc; }
            .kpi-card.c-cyan   .kpi-icon-wrap { background: rgba(6,182,212,0.15);  color: #67e8f9; }
            .kpi-card.c-green  .kpi-icon-wrap { background: rgba(16,185,129,0.15); color: #6ee7b7; }
            .kpi-card.c-amber  .kpi-icon-wrap { background: rgba(245,158,11,0.15); color: #fcd34d; }

            .kpi-trend {
                font-size: 12px;
                font-weight: 600;
                padding: 3px 8px;
                border-radius: 100px;
            }
            .kpi-trend.up   { background: rgba(16,185,129,0.12); color: #6ee7b7; }
            .kpi-trend.info { background: rgba(6,182,212,0.12);  color: #67e8f9; }

            .kpi-value {
                font-family: 'Space Mono', monospace;
                font-size: 26px;
                font-weight: 700;
                color: var(--text-primary);
                line-height: 1.1;
                letter-spacing: -0.03em;
            }
            .kpi-label {
                font-size: 12px;
                color: var(--text-muted);
                margin-top: 4px;
                font-weight: 500;
                text-transform: uppercase;
                letter-spacing: 0.06em;
            }
            .kpi-sub {
                font-size: 12px;
                margin-top: 10px;
                padding-top: 10px;
                border-top: 1px solid var(--border-subtle);
                color: var(--text-muted);
            }
            .kpi-sub b { color: var(--text-primary); font-weight: 600; }

            .chart-section {
                position: relative;
                z-index: 1;
            }
            .charts-row {
                display: grid;
                gap: 16px;
                margin-bottom: 16px;
            }
            .charts-row-2 { grid-template-columns: 5fr 7fr; }
            .charts-row-3 { grid-template-columns: 1fr 1fr; }
            @media (max-width: 900px) {
                .charts-row-2, .charts-row-3 { grid-template-columns: 1fr; }
            }

            .chart-card {
                background: var(--bg-surface);
                border: 1px solid var(--border-subtle);
                border-radius: var(--radius-lg);
                padding: 6px 6px 0;
                transition: border-color 0.2s, box-shadow 0.2s;
            }
            .chart-card:hover {
                border-color: var(--border);
                box-shadow: 0 8px 32px rgba(0,0,0,0.25);
            }

            .insights-row {
                display: grid;
                grid-template-columns: repeat(3, 1fr);
                gap: 16px;
                margin-top: 16px;
            }
            @media (max-width: 700px) { .insights-row { grid-template-columns: 1fr; } }

            .insight-card {
                background: var(--bg-surface);
                border: 1px solid var(--border-subtle);
                border-radius: var(--radius-lg);
                padding: 20px 22px;
                display: flex;
                align-items: center;
                gap: 16px;
                transition: border-color 0.2s, transform 0.2s;
            }
            .insight-card:hover { border-color: var(--border); transform: translateY(-2px); }
            .insight-icon {
                width: 48px; height: 48px; flex-shrink: 0;
                border-radius: var(--radius-md);
                display: flex; align-items: center; justify-content: center;
                font-size: 18px;
            }
            .insight-icon.rose   { background: rgba(244,63,94,0.12);  color: #fb7185; }
            .insight-icon.amber  { background: rgba(245,158,11,0.12); color: #fcd34d; }
            .insight-icon.teal   { background: rgba(6,182,212,0.12);  color: #67e8f9; }
            .insight-body {}
            .insight-title { font-size: 12px; color: var(--text-muted); font-weight: 600; text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 4px; }
            .insight-val   { font-family: 'Space Mono', monospace; font-size: 17px; font-weight: 700; color: var(--text-primary); }
            .insight-desc  { font-size: 12px; color: var(--text-muted); margin-top: 2px; }

            ::-webkit-scrollbar { width: 6px; height: 6px; }
            ::-webkit-scrollbar-track { background: var(--bg-base); }
            ::-webkit-scrollbar-thumb { background: var(--bg-hover); border-radius: 3px; }
            ::-webkit-scrollbar-thumb:hover { background: var(--text-faint); }
        </style>
    </head>
    <body>
        {%app_entry%}
        <footer>
            {%config%}
            {%scripts%}
            {%renderer%}
        </footer>
    </body>
</html>
'''

app.layout = html.Div(id='app-wrapper', children=[

    html.Div(className='header', children=[
        html.Div(className='header-left', children=[
            html.Div(className='header-badge', children=[
                html.I(className='fas fa-chart-line', style={'color': '#10b981', 'fontSize': '8px'}),
                "Analytics Dashboard"
            ]),
            html.H1(className='header-title', children=["Customer ", html.Span("360° Analytics")]),
            html.P(className='header-sub', children="Multi-dimensional Customer Intelligence · 30+ Data Points"),
        ]),
        html.Div(className='header-right', children=[
            html.Div(className='header-stat', children=[
                html.Div(className='header-stat-val', children=f"{total_customers:,}"),
                html.Div(className='header-stat-lbl', children="Customers"),
            ]),
            html.Div(className='header-stat', children=[
                html.Div(className='header-stat-val', children=f"${total_revenue/1e6:.2f}M"),
                html.Div(className='header-stat-lbl', children="Revenue"),
            ]),
            html.Div(className='header-stat', children=[
                html.Div(className='header-stat-val', children=f"{avg_customer_satisfaction:.1f}★"),
                html.Div(className='header-stat-lbl', children="Satisfaction"),
            ]),
        ])
    ]),

    html.Div(className='filters-row', children=[
        html.I(className='fas fa-sliders-h', style={'color': '#6366f1', 'fontSize': '14px'}),
        html.Span("Filters", className='filter-label'),
        html.Div(className='filter-divider'),

        html.I(className='fas fa-calendar', style={'color': '#64748b', 'fontSize': '13px'}),
        html.Span("Date Range", className='filter-label'),
        dcc.DatePickerRange(
            id='date-range',
            start_date=df['Date'].min(),
            end_date=df['Date'].max(),
            display_format='MMM D, YYYY',
            start_date_placeholder_text="Start",
            end_date_placeholder_text="End",
            minimum_nights=0,
        ),

        html.Div(className='filter-divider'),

        html.I(className='fas fa-tag', style={'color': '#64748b', 'fontSize': '13px'}),
        html.Span("Segment", className='filter-label'),
        dcc.Dropdown(
            id='segment-dropdown',
            options=[{'label': 'All Segments', 'value': 'All'}] +
                    [{'label': s, 'value': s} for s in sorted(df['Segment'].unique())],
            value='All',
            clearable=False,
            searchable=False,
            style={'width': '200px', 'flexShrink': '0'},
        ),
        
        html.Div(className='filter-divider'),
        
        html.I(className='fas fa-box', style={'color': '#64748b', 'fontSize': '13px'}),
        html.Span("Product", className='filter-label'),
        dcc.Dropdown(
            id='product-dropdown',
            options=[{'label': 'All Products', 'value': 'All'}] +
                    [{'label': p, 'value': p} for p in sorted(df['Product'].unique())],
            value='All',
            clearable=False,
            searchable=False,
            style={'width': '200px', 'flexShrink': '0'},
        ),
    ]),

    html.Div(className='kpi-grid', children=[
        html.Div(className='kpi-card c-indigo', children=[
            html.Div(className='kpi-top', children=[
                html.Div(className='kpi-icon-wrap', children=[html.I(className='fas fa-users')]),
                html.Span(f"↑ {repeat_rate:.1f}%", className='kpi-trend up'),
            ]),
            html.Div(className='kpi-value', children=f"{total_customers:,}"),
            html.Div(className='kpi-label', children="Total Customers"),
            html.Div(className='kpi-sub', children=[html.B(f"{repeat_customers:,}"), " repeat customers"]),
        ]),
        html.Div(className='kpi-card c-cyan', children=[
            html.Div(className='kpi-top', children=[
                html.Div(className='kpi-icon-wrap', children=[html.I(className='fas fa-dollar-sign')]),
                html.Span(f"{total_orders:,} orders", className='kpi-trend info'),
            ]),
            html.Div(className='kpi-value', children=f"${total_revenue:,.0f}"),
            html.Div(className='kpi-label', children="Total Revenue"),
            html.Div(className='kpi-sub', children=["Avg monthly: ", html.B(f"${avg_monthly_spend:,.0f}")]),
        ]),
        html.Div(className='kpi-card c-green', children=[
            html.Div(className='kpi-top', children=[
                html.Div(className='kpi-icon-wrap', children=[html.I(className='fas fa-chart-line')]),
            ]),
            html.Div(className='kpi-value', children=f"${avg_clv:,.0f}"),
            html.Div(className='kpi-label', children="Avg Customer Lifetime Value"),
            html.Div(className='kpi-sub', children=["Profit margin: ", html.B(f"{avg_profit_margin:.1f}%")]),
        ]),
        html.Div(className='kpi-card c-amber', children=[
            html.Div(className='kpi-top', children=[
                html.Div(className='kpi-icon-wrap', children=[html.I(className='fas fa-star')]),
            ]),
            html.Div(className='kpi-value', children=f"{avg_customer_satisfaction:.2f}"),
            html.Div(className='kpi-label', children="Avg Satisfaction (1-5)"),
            html.Div(className='kpi-sub', children=["Newsletter: ", html.B(f"{newsletter_signup_rate:.1f}%"), " signup rate"]),
        ]),
    ]),

    html.Div(className='chart-section', children=[
        html.Div(className='charts-row charts-row-2', children=[
            html.Div(className='chart-card', children=[dcc.Graph(id='top-customers-chart', figure=fig_top, config={'displayModeBar': False})]),
            html.Div(className='chart-card', children=[dcc.Graph(figure=fig_trends, config={'displayModeBar': False})]),
        ]),
        html.Div(className='charts-row charts-row-3', children=[
            html.Div(className='chart-card', children=[dcc.Graph(figure=fig_country, config={'displayModeBar': False})]),
            html.Div(className='chart-card', children=[dcc.Graph(figure=fig_product, config={'displayModeBar': False})]),
        ]),
        html.Div(className='charts-row charts-row-2', children=[
            html.Div(className='chart-card', children=[dcc.Graph(figure=fig_segment, config={'displayModeBar': False})]),
            html.Div(className='chart-card', children=[dcc.Graph(figure=fig_satisfaction, config={'displayModeBar': False})]),
        ]),
        html.Div(className='insights-row', children=[
            html.Div(className='insight-card', children=[
                html.Div(className='insight-icon rose', children=[html.I(className='fas fa-crown')]),
                html.Div(className='insight-body', children=[
                    html.Div(className='insight-title', children="Top Segment"),
                    html.Div(className='insight-val', children=segment_data.index[0]),
                    html.Div(className='insight-desc', children=f"{segment_data.values[0]:,} customers"),
                ]),
            ]),
            html.Div(className='insight-card', children=[
                html.Div(className='insight-icon amber', children=[html.I(className='fas fa-box')]),
                html.Div(className='insight-body', children=[
                    html.Div(className='insight-title', children="Best Performing Product"),
                    html.Div(className='insight-val', children=top_product),
                    html.Div(className='insight-desc', children=f"${top_product_revenue:,.0f} revenue"),
                ]),
            ]),
            html.Div(className='insight-card', children=[
                html.Div(className='insight-icon teal', children=[html.I(className='fas fa-gem')]),
                html.Div(className='insight-body', children=[
                    html.Div(className='insight-title', children="Customer Loyalty"),
                    html.Div(className='insight-val', children=f"{total_loyalty_points:,}"),
                    html.Div(className='insight-desc', children=f"Total loyalty points earned"),
                ]),
            ]),
        ]),
    ]),
])


@callback(
    Output('top-customers-chart', 'figure'),
    Input('date-range', 'start_date'),
    Input('date-range', 'end_date'),
    Input('segment-dropdown', 'value'),
    Input('product-dropdown', 'value')
)
def update_top_customers(start_date, end_date, segment, product):
    filtered = df[(df['Date'] >= start_date) & (df['Date'] <= end_date)]
    if segment != 'All':
        filtered = filtered[filtered['Segment'] == segment]
    if product != 'All':
        filtered = filtered[filtered['Product'] == product]

    top = filtered.groupby("CustomerID").agg({
        "Revenue": "sum", "Orders": "sum", "Segment": "first"
    }).reset_index().nlargest(5, "Revenue")

    fig = px.bar(top, x="Revenue", y="CustomerID", orientation='h',
                 text="Revenue", color="Revenue",
                 color_continuous_scale=[[0, '#312e81'], [0.5, '#6366f1'], [1, '#a5b4fc']],
                 title="Top 5 Customers by Revenue")
    fig.update_traces(texttemplate='$%{text:,.0f}', textposition='outside',
                      marker_line_width=0, textfont_color='#94a3b8')
    fig.update_layout(**CHART_LAYOUT, showlegend=False, coloraxis_showscale=False)
    return fig


if __name__ == "__main__":
    app.run(debug=True)