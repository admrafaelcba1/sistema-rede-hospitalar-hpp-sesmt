def inject_css(st):
    st.markdown(
        """
        <style>
        :root {
            --azul-escuro: #183B56;
            --azul: #2563EB;
            --verde: #10B981;
            --amarelo: #F59E0B;
            --vermelho: #DC2626;
            --cinza-bg: #F6F8FB;
            --cinza-card: #FFFFFF;
            --texto: #1F2937;
        }
        .main { background-color: var(--cinza-bg); }
        .block-container { padding-top: 1.2rem; padding-bottom: 2rem; max-width: 1420px; }
        h1, h2, h3 { color: var(--azul-escuro); letter-spacing: -0.02em; }
        [data-testid="stSidebar"] { background: linear-gradient(180deg, #102A43 0%, #183B56 100%); }
        [data-testid="stSidebar"] * { color: #F8FAFC !important; }
        .hero {
            padding: 1.5rem 1.6rem;
            border-radius: 22px;
            background: linear-gradient(135deg, #0F2742 0%, #1E5AA8 55%, #0EA5E9 100%);
            color: white;
            box-shadow: 0 12px 30px rgba(15, 39, 66, 0.18);
            margin-bottom: 1.1rem;
        }
        .hero h1 { color: white; margin-bottom: 0.2rem; font-size: 2.0rem; }
        .hero p { color: #E0F2FE; font-size: 1.02rem; margin-bottom: 0; }
        .metric-card {
            border: 1px solid #E5E7EB;
            border-radius: 18px;
            padding: 1rem 1rem;
            background: white;
            box-shadow: 0 8px 24px rgba(31, 41, 55, 0.06);
            min-height: 115px;
        }
        .metric-label { color: #64748B; font-size: .83rem; font-weight: 700; text-transform: uppercase; letter-spacing: .04em; }
        .metric-value { color: #0F2742; font-size: 1.75rem; font-weight: 800; margin-top: .2rem; }
        .metric-note { color: #64748B; font-size: .84rem; margin-top: .3rem; }
        .alert-box {
            padding: .85rem 1rem;
            border-radius: 14px;
            background: #FFF7ED;
            border-left: 6px solid #F97316;
            margin-bottom: .65rem;
            box-shadow: 0 5px 16px rgba(249, 115, 22, 0.08);
        }
        .ok-box {
            padding: .85rem 1rem;
            border-radius: 14px;
            background: #ECFDF5;
            border-left: 6px solid #10B981;
            margin-bottom: .65rem;
        }
        .section-card {
            background: white;
            border-radius: 18px;
            border: 1px solid #E5E7EB;
            box-shadow: 0 8px 24px rgba(31, 41, 55, 0.05);
            padding: 1.1rem 1.2rem;
            margin-bottom: .9rem;
        }
        .badge {
            display: inline-block;
            padding: .25rem .55rem;
            border-radius: 999px;
            font-size: .78rem;
            font-weight: 700;
            background: #E0F2FE;
            color: #075985;
            margin-right: .25rem;
        }
        .badge-red { background: #FEE2E2; color: #991B1B; }
        .badge-yellow { background: #FEF3C7; color: #92400E; }
        .badge-green { background: #D1FAE5; color: #065F46; }
        .footer-note { color:#64748B; font-size:.82rem; }
        .decision-card {
            background: linear-gradient(180deg, #FFFFFF 0%, #F8FAFC 100%);
            border: 1px solid #E2E8F0;
            border-left: 7px solid #2563EB;
            border-radius: 18px;
            padding: 1rem 1.1rem;
            margin-bottom: .8rem;
            box-shadow: 0 8px 22px rgba(15, 39, 66, 0.06);
        }
        .decision-title {
            font-size: 1.05rem;
            font-weight: 800;
            color: #0F2742;
            margin-bottom: .35rem;
        }
        .decision-line {
            color: #334155;
            font-size: .93rem;
            margin-top: .18rem;
        }
        div[data-testid="stMetric"] {
            background: white;
            border: 1px solid #E5E7EB;
            padding: 0.85rem;
            border-radius: 16px;
            box-shadow: 0 8px 24px rgba(31,41,55,.05);
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
