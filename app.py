import dash
from dash import html, dcc, Input, Output, State, ALL
import dash_bootstrap_components as dbc
import requests
import plotly.graph_objects as go
import re

# =-=-=-=-=-=-=-=-=-=-=-=-=-=-=
# 1. FUNÇÕES DE BACKEND (APIs)
# =-=-=-=-=-=-=-=-=-=-=-=-=-=-=

def buscar_taxas_macro():
    try:
        url = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.432/dados/ultimos/1?formato=json"
        resposta = requests.get(url, timeout=5).json()
        valor_selic = float(resposta[0]['valor'])
        selic = f"{valor_selic:.2f}%"
        valor_cdi = valor_selic - 0.10
        cdi = f"{valor_cdi:.2f}%"
    except Exception:
        selic = "10.50%"
        cdi = "10.40%"
    return selic, cdi

def buscar_ipca_atual():
    try:
        url = "https://servicodados.ibge.gov.br/api/v3/agregados/1737/periodos/-12/variaveis/2265?localidades=BR"
        resposta = requests.get(url, timeout=5).json()
        valor_ipca = resposta[0]['resultados'][0]['series'][0]['serie']
        ultimo_mes = list(valor_ipca.values())[-1]
        ipca = f"{float(ultimo_mes):.2f}%"
    except Exception:
        ipca = "4.50%"
    return ipca

def puxar_carteira_b3_mock():
    return {
        "acoes": [
            {"ticker": "PETR4", "nome": "Petrobras", "quantidade": 50, "cotacao": 38.50},
            {"ticker": "VALE3", "nome": "Vale S.A.", "quantidade": 20, "cotacao": 63.20}
        ],
        "fiis": [
            {"ticker": "MXRF11", "nome": "Maxi Renda", "quantidade": 150, "cotacao": 10.15},
            {"ticker": "HGLG11", "nome": "CGHG Logística", "quantidade": 12, "cotacao": 166.40}
        ]
    }

taxa_selic, taxa_cdi = buscar_taxas_macro()
taxa_ipca = buscar_ipca_atual()

meses_historico = ["Jan", "Fev", "Mar", "Abr", "Mai"]
valores_historico = [4500, 5200, 5800, 6100, 6720]

# =-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=
# 2. CONFIGURAÇÃO E LAYOUT DO APP
# =-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=

app = dash.Dash(
    __name__, 
    external_stylesheets=[dbc.themes.BOOTSTRAP],
    suppress_callback_exceptions=True
)

CORES = {
    "fundo": "#E2F5E9",        
    "card_bg": "#FFFFFF",      
    "verde_escuro": "#1E4620", 
    "sidebar_bg": "#C3ebd4",
    "bloqueado": "#6C757D"     
}

# Objeto em memória do servidor que armazena os dados das variáveis de forma estável
ESTADO_GLOBAL = {
    "reserva_atual": 2896.00,
    "reserva_meta": 10000.00,
    "valor_simulado": 4000.00,
    "taxa_simulada": 10.50,          
    "tempo_simulado": 10,            
    "tipo_calculo": "oportunidade"    
}

app.layout = dbc.Container(
    style={"backgroundColor": CORES["fundo"], "minHeight": "100vh", "padding": "20px"},
    fluid=True,
    children=[
        
        dcc.Store(id="dados-usuario-sessao", storage_type="session"),
        dcc.Store(id="aba-ativa-store", data="dash"), 
        
        # === QUADRADINHO DE LOGIN (ESTILO INVESTIDOR 10) ===
        dbc.Modal(
            id="modal-login",
            is_open=True,              
            keyboard=False,           
            backdrop="static",        
            centered=True,            
            children=[
                dbc.ModalBody([
                    html.Div([
                        html.H3("🌱 EcoFinance", className="text-center", style={"color": CORES["verde_escuro"], "fontWeight": "bold", "marginBottom": "5px"}),
                        html.P("Acesse sua conta de simulação", className="text-center text-muted small mb-4"),
                        
                        html.Label("Nome Completo", className="text-start d-block small mb-1", style={"fontWeight": "500", "color": CORES["verde_escuro"]}),
                        dcc.Input(
                            id="login-nome", type="text", placeholder="Digite seu nome completo", className="form-control mb-2",
                            style={"borderRadius": "8px", "height": "38px", "textAlign": "left", "paddingLeft": "12px"}
                        ),
                        
                        html.Label("CPF", className="text-start d-block small mb-1", style={"fontWeight": "500", "color": CORES["verde_escuro"]}),
                        dcc.Input(
                            id="login-cpf", type="text", placeholder="000.000.000-00", maxLength=14, className="form-control mb-2",
                            style={"borderRadius": "8px", "height": "38px", "textAlign": "left", "paddingLeft": "12px"}
                        ),

                        html.Label("E-mail", className="text-start d-block small mb-1", style={"fontWeight": "500", "color": CORES["verde_escuro"]}),
                        dcc.Input(
                            id="login-usuario", type="email", placeholder="exemplo@ecofinance.com", className="form-control mb-2",
                            style={"borderRadius": "8px", "height": "38px", "textAlign": "left", "paddingLeft": "12px"}
                        ),
                        
                        html.Label("Senha", className="text-start d-block small mb-1", style={"fontWeight": "500", "color": CORES["verde_escuro"]}),
                        dcc.Input(
                            id="login-senha", type="password", placeholder="••••••••", className="form-control mb-4",
                            style={"borderRadius": "8px", "height": "38px", "textAlign": "left", "paddingLeft": "12px"}
                        ),
                        
                        html.Div(id="mensagem-erro-login", className="text-center text-danger small mb-2", style={"fontWeight": "500"}),
                        
                        html.Div([
                            dbc.Button(
                                "Entrar no Dashboard", id="btn-confirmar-login", color="success", className="w-100 p-2",
                                style={"backgroundColor": CORES["verde_escuro"], "border": "none", "borderRadius": "8px", "fontWeight": "bold"}
                            )
                        ], className="text-center")
                    ], className="p-2")
                ])
            ],
            style={"boxShadow": "0px 10px 30px rgba(0,0,0,0.15)", "borderRadius": "15px"}
        ),

        # --- LINHA DO CABEÇALHO ---
        dbc.Row(
            align="center",
            className="mb-4",
            children=[
                dbc.Col(html.H4("🌱 EcoFinance", style={"color": CORES["verde_escuro"], "fontWeight": "bold"}), width=3),
                dbc.Col(html.H2(id="boas-vindas-principal", className="text-center", style={"color": "#111"}), width=6),
                dbc.Col(html.Div(id="perfil-usuario-topo", className="text-end"), width=3),
            ]
        ),
        
        # --- CORPO PRINCIPAL ---
        dbc.Row([
            dbc.Col(
                width=11,
                id="conteudo-dinamico-abas"
            ),
            
            # NAV BAR DA DIREITA
            dbc.Col(
                width=1,
                style={"backgroundColor": CORES["sidebar_bg"], "borderRadius": "15px", "minHeight": "70vh", "padding": "15px 5px"},
                children=[
                    html.Div([
                        html.Button("📊\nDash", id="btn-aba-dash", className="w-100 mb-3 btn btn-light", style={"fontSize": "12px", "whiteSpace": "pre-line", "borderRadius": "10px", "padding": "10px 5px", "fontWeight": "bold", "border": "none"}),
                        html.Button("🎯\nMetas", id="btn-aba-metas", className="w-100 mb-3 btn btn-link text-decoration-none", style={"fontSize": "12px", "whiteSpace": "pre-line", "borderRadius": "10px", "padding": "10px 5px", "fontWeight": "bold", "border": "none"}),
                        html.Button("🥇\nConquistas", id="btn-aba-conquistas", className="w-100 mb-3 btn btn-link text-decoration-none", style={"fontSize": "12px", "whiteSpace": "pre-line", "borderRadius": "10px", "padding": "10px 5px", "fontWeight": "bold", "border": "none"}),
                        html.Button("➗\nSimular", id="btn-aba-simular", className="w-100 mb-3 btn btn-link text-decoration-none", style={"fontSize": "12px", "whiteSpace": "pre-line", "borderRadius": "10px", "padding": "10px 5px", "fontWeight": "bold", "border": "none"}),
                    ], className="text-center")
                ]
            )
        ])
    ]
)

# =-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=
# 3. INTERATIVIDADE E SISTEMA DE CRUZA DE DADOS
# =-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=

@app.callback(
    Output("login-cpf", "value"),
    [Input("login-cpf", "value")]
)
def aplicar_mascara_cpf(texto_cpf):
    if not texto_cpf: return ""
    apenas_numeros = re.sub(r"\D", "", texto_cpf)
    if len(apenas_numeros) <= 3: return apenas_numeros
    elif len(apenas_numeros) <= 6: return f"{apenas_numeros[:3]}.{apenas_numeros[3:]}"
    elif len(apenas_numeros) <= 9: return f"{apenas_numeros[:3]}.{apenas_numeros[3:6]}.{apenas_numeros[6:]}"
    else: return f"{apenas_numeros[:3]}.{apenas_numeros[3:6]}.{apenas_numeros[6:9]}-{apenas_numeros[9:11]}"

@app.callback(
    [Output("modal-login", "is_open"), Output("mensagem-erro-login", "children"), Output("dados-usuario-sessao", "data")],
    [Input("btn-confirmar-login", "n_clicks")],
    [State("login-nome", "value"), State("login-cpf", "value"), State("login-usuario", "value"), State("login-senha", "value")]
)
def gerenciar_login(n_clicks, nome, cpf, email, sentinel):
    if n_clicks is None: return True, "", None
    if nome and cpf and email and sentinel: return False, "", {"nome": nome}
    else: return True, "Por favor, preencha todos os campos (Nome, CPF, E-mail e Senha).", None

@app.callback(
    Output("aba-ativa-store", "data"),
    [Input("btn-aba-dash", "n_clicks"),
     Input("btn-aba-metas", "n_clicks"),
     Input("btn-aba-conquistas", "n_clicks"),
     Input("btn-aba-simular", "n_clicks")],
    [State("aba-ativa-store", "data")]
)
def alternar_abas(n_dash, n_metas, n_conq, n_sim, aba_atual):
    ctx = dash.callback_context
    if not ctx.triggered: return aba_atual
    id_botao = ctx.triggered[0]["prop_id"].split(".")[0]
    if id_botao == "btn-aba-dash": return "dash"
    elif id_botao == "btn-aba-metas": return "metas"
    elif id_botao == "btn-aba-conquistas": return "conquistas"
    elif id_botao == "btn-aba-simular": return "simular"
    return aba_atual

# === FUNÇÃO DE CHECAGEM DAS 15 MEDALHAS ===
def renderizar_medalhas_html(res_at, res_me, val_sim):
    porcentagem = (res_at / res_me) * 100
    carteira = puxar_carteira_b3_mock()
    patrimonio_b3 = sum(i["quantidade"] * i["cotacao"] for i in carteira["acoes"]) + sum(i["quantidade"] * i["cotacao"] for i in carteira["fiis"])
    total_cotas_fiis = sum(i["quantidade"] for i in carteira["fiis"])
    tem_petr4 = any(i["ticker"] == "PETR4" for i in carteira["acoes"])
    tem_vale3 = any(i["ticker"] == "VALE3" for i in carteira["acoes"])

    ESTILOS = {
        "ok": {"backgroundColor": "#D4EDDA", "color": "#155724", "border": "1px solid #C3E6CB"},
        "fii": {"backgroundColor": "#F5EFFF", "color": "#5B2C91", "border": "1px solid #E1D0F5"},
        "blue": {"backgroundColor": "#CCE5FF", "color": "#004085", "border": "1px solid #B8DAFF"},
        "ouro": {"backgroundColor": "#FFF3CD", "color": "#856404", "border": "1px solid #FFEBAA"},
        "b3": {"backgroundColor": "#E8F4F8", "color": "#1D6F8A", "border": "1px solid #BCE1EC"},
        "meta": {"backgroundColor": "#FCE8E6", "color": "#A83232", "border": "1px solid #F9C7C4"},
        "lock": {"backgroundColor": "#F8F9FA", "border": "1px dashed #CED4DA", "color": "#6C757D"}
    }

    m, s = {}, {}
    m[1], s[1] = ([html.H5("🌱"), html.Strong("1. Primeiro Passo"), html.P("Iniciado!", className="mb-0")], ESTILOS["ok"]) if porcentagem > 0 else ([html.H5("🔒"), html.Strong("1. Primeiro Passo"), html.P("Poupe R$ 1+")], ESTILOS["lock"])
    m[2], s[2] = ([html.H5("🏃‍♂️"), html.Strong("2. Meio Caminho"), html.P("50% Concluído")], ESTILOS["blue"]) if porcentagem >= 50 else ([html.H5("🔒"), html.Strong("2. Meio Caminho"), html.P("Falta pouco")], ESTILOS["lock"])
    m[3], s[3] = ([html.H5("👑"), html.Strong("3. Poupador Elite"), html.P("Meta Concluída!")], ESTILOS["ouro"]) if porcentagem >= 100 else ([html.H5("🔒"), html.Strong("3. Poupador Elite"), html.P("Chegar a 100%")], ESTILOS["lock"])
    m[4], s[4] = ([html.H5("🛡️"), html.Strong("4. Super Seguro"), html.P("Reserva R$ 12k+")], ESTILOS["ok"]) if res_at >= 12000 else ([html.H5("🔒"), html.Strong("4. Super Seguro"), html.P("Ter R$ 12k")], ESTILOS["lock"])
    m[5], s[5] = ([html.H5("🦥"), html.Strong("5. Alerta de Caixa"), html.P("Abaixo de R$ 500")], ESTILOS["meta"]) if res_at < 500 else ([html.H5("🔒"), html.Strong("5. Caixa Protegido"), html.P("Cofre > R$ 500")], ESTILOS["lock"])
    m[6], s[6] = ([html.H5("🚀"), html.Strong("6. Tubarão da Bolsa"), html.P("R$ 3k+ investidos")], ESTILOS["b3"]) if patrimonio_b3 >= 3000 else ([html.H5("🔒"), html.Strong("6. Tubarão da Bolsa"), html.P("Falta aporte")], ESTILOS["lock"])
    m[7], s[7] = ([html.H5("🐋"), html.Strong("7. Investidor Pro"), html.P("R$ 5k+ investidos")], ESTILOS["ouro"]) if patrimonio_b3 >= 5000 else ([html.H5("🔒"), html.Strong("7. Investidor Pro"), html.P("Aporte R$ 5k")], ESTILOS["lock"])
    m[8], s[8] = ([html.H5("🏢"), html.Strong("8. Viver de Renda"), html.P("100+ Cotas FIIs")], ESTILOS["fii"]) if total_cotas_fiis >= 100 else ([html.H5("🔒"), html.Strong("8. Viver de Renda"), html.P("Ter 100+ cotas FII")], ESTILOS["lock"])
    m[9], s[9] = ([html.H5("⛽"), html.Strong("9. Sócio Estatal"), html.P("Possui PETR4")], ESTILOS["ok"]) if tem_petr4 else ([html.H5("🔒"), html.Strong("9. Sócio Estatal"), html.P("Comprar PETR4")], ESTILOS["lock"])
    m[10], s[10] = ([html.H5("⛏️"), html.Strong("10. Magnata Vale"), html.P("Possui VALE3")], ESTILOS["b3"]) if tem_vale3 else ([html.H5("🔒"), html.Strong("10. Magnata Vale"), html.P("Comprar VALE3")], ESTILOS["lock"])
    m[11], s[11] = ([html.H5("🎯"), html.Strong("11. Foco no Futuro"), html.P("Meta >= R$ 5k")], ESTILOS["meta"]) if res_me >= 5000 else ([html.H5("🔒"), html.Strong("11. Foco no Futuro"), html.P("Meta >= R$ 5k")], ESTILOS["lock"])
    m[12], s[12] = ([html.H5("🏛️"), html.Strong("12. Visão Avançada"), html.P("Meta >= R$ 15k")], ESTILOS["ouro"]) if res_me >= 15000 else ([html.H5("🔒"), html.Strong("12. Visão Avançada"), html.P("Meta >= R$ 15k")], ESTILOS["lock"])
    m[13], s[13] = ([html.H5("📉"), html.Strong("13. Poupador Real"), html.P("Simulou < R$ 1k")], ESTILOS["blue"]) if 0 < val_sim < 1000 else ([html.H5("🔒"), html.Strong("13. Poupador Real"), html.P("Simular < R$ 1k")], ESTILOS["lock"])
    m[14], s[14] = ([html.H5("💰"), html.Strong("14. Aporte Forte"), html.P("Simulou R$ 10k+")], ESTILOS["ok"]) if val_sim >= 10000 else ([html.H5("🔒"), html.Strong("14. Aporte Forte"), html.P("Simular R$ 10k+")], ESTILOS["lock"])
    m[15], s[15] = ([html.H5("🔮"), html.Strong("15. Bola de Neve"), html.P("Simulou R$ 50k+")], ESTILOS["ouro"]) if val_sim >= 50000 else ([html.H5("🔒"), html.Strong("15. Bola de Neve"), html.P("Simular R$ 50k+")], ESTILOS["lock"])

    return m, s

# === O SUPER CALLBACK REMODELADO COM PATTERN-MATCHING COMPLETO ===
@app.callback(
    [Output("conteudo-dinamico-abas", "children"),
     Output("btn-aba-dash", "style"), Output("btn-aba-dash", "className"),
     Output("btn-aba-metas", "style"), Output("btn-aba-metas", "className"),
     Output("btn-aba-conquistas", "style"), Output("btn-aba-conquistas", "className"),
     Output("btn-aba-simular", "style"), Output("btn-aba-simular", "className"),
     Output("boas-vindas-principal", "children"), Output("perfil-usuario-topo", "children")],
    [Input("aba-ativa-store", "data"),
     Input("dados-usuario-sessao", "data"),
     Input({"type": "dinamico-input", "index": ALL}, "value"),
     Input({"type": "dinamico-select", "index": ALL}, "value")]
)
def renderizar_painel_unificado_final(aba_ativa, dados_sessao, valores_dinamicos, selecoes_dinamicas):
    if dados_sessao is None:
        return dash.no_update, dash.no_update, dash.no_update, dash.no_update, dash.no_update, dash.no_update, dash.no_update, dash.no_update, dash.no_update, "Bem-vindo!", "👤 Visitante"

    # Intercepta as mudanças nas caixas de texto de forma segura via Context
    ctx = dash.callback_context
    if ctx.triggered:
        prop_id = ctx.triggered[0]["prop_id"]
        val_gatilho = ctx.triggered[0]["value"]
        
        if val_gatilho is not None:
            if "dinamico-input" in prop_id:
                v_num = float(val_gatilho)
                if "reserva-atual" in prop_id: ESTADO_GLOBAL["reserva_atual"] = v_num
                elif "reserva-meta" in prop_id and v_num > 0: ESTADO_GLOBAL["reserva_meta"] = v_num
                elif "valor-simulacao" in prop_id: ESTADO_GLOBAL["valor_simulado"] = v_num
                elif "taxa-simulacao" in prop_id: ESTADO_GLOBAL["taxa_simulada"] = v_num
                elif "tempo-simulacao" in prop_id: ESTADO_GLOBAL["tempo_simulado"] = int(v_num)
            elif "dinamico-select" in prop_id:
                if "tipo-calculo" in prop_id: ESTADO_GLOBAL["tipo_calculo"] = val_gatilho

    res_at = ESTADO_GLOBAL["reserva_atual"]
    res_me = ESTADO_GLOBAL["reserva_meta"]
    val_sim = ESTADO_GLOBAL["valor_simulado"]
    tax_sim = ESTADO_GLOBAL["taxa_simulada"]
    tem_sim = ESTADO_GLOBAL["tempo_simulado"]
    tip_calc = ESTADO_GLOBAL["tipo_calculo"]

    nome_completo = dados_sessao.get("nome", "Investidor")
    saudacao = f"Bem-vindo, {nome_completo.split()[0]}!"
    perfil = f"👤 {nome_completo}"

    estilo_ativo = {"fontSize": "12px", "whiteSpace": "pre-line", "borderRadius": "10px", "padding": "10px 5px", "fontWeight": "bold", "border": "none", "backgroundColor": "#FFFFFF", "color": CORES["verde_escuro"], "boxShadow": "0px 3px 8px rgba(0,0,0,0.1)"}
    class_ativa = "w-100 mb-3 btn btn-light"
    estilo_inativo = {"fontSize": "12px", "whiteSpace": "pre-line", "borderRadius": "10px", "padding": "10px 5px", "fontWeight": "bold", "border": "none", "backgroundColor": "transparent", "color": "#2C3E50"}
    class_inativa = "w-100 mb-3 btn btn-link text-decoration-none"
    
    s_dash, c_dash = (estilo_ativo, class_ativa) if (aba_ativa == "dash") else (estilo_inativo, class_inativa)
    s_metas, c_metas = (estilo_ativo, class_ativa) if (aba_ativa == "metas") else (estilo_inativo, class_inativa)
    s_conq, c_conq = (estilo_ativo, class_ativa) if (aba_ativa == "conquistas") else (estilo_inativo, class_inativa)
    s_sim, c_sim = (estilo_ativo, class_ativa) if (aba_ativa == "simular") else (estilo_inativo, class_inativa)

    carteira = puxar_carteira_b3_mock()
    total_acoes = sum(item["quantidade"] * item["cotacao"] for item in carteira["acoes"])
    total_fiis = sum(item["quantidade"] * item["cotacao"] for item in carteira["fiis"])
    patrimonio_total = total_acoes + total_fiis
    patrimonio_formatado = f"R$ {patrimonio_total:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

    # TELA 1: DASHBOARD
    layout_acoes = []
    for acao in carteira["acoes"]:
        subtotal = acao["quantidade"] * acao["cotacao"]
        layout_acoes.append(html.Div([
            html.Div([html.Strong(acao["ticker"], style={"color": CORES["verde_escuro"]}), html.Span(f" - {acao['nome']}", className="text-muted small"), html.Span(f"R$ {subtotal:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."), className="float-end", style={"fontWeight": "bold"})]),
            html.Small(f"{acao['quantidade']} cotas × R$ {acao['cotacao']:.2f}".replace(".", ","), className="text-muted"), html.Hr(className="my-2", style={"opacity": "0.1"})
        ]))
    layout_fiis = []
    for fii in carteira["fiis"]:
        subtotal = fii["quantidade"] * fii["cotacao"]
        layout_fiis.append(html.Div([
            html.Div([html.Strong(fii["ticker"], style={"color": "#3498DB"}), html.Span(f" - {fii['nome']}", className="text-muted small"), html.Span(f"R$ {subtotal:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."), className="float-end", style={"fontWeight": "bold"})]),
            html.Small(f"{fii['quantidade']} cotas × R$ {fii['cotacao']:.2f}".replace(".", ","), className="text-muted"), html.Hr(className="my-2", style={"opacity": "0.1"})
        ]))

    fig_patrimonio = go.Figure()
    fig_patrimonio.add_trace(go.Scatter(x=meses_historico, y=valores_historico, mode='lines+markers', line=dict(color=CORES["verde_escuro"], width=3), marker=dict(size=6, color=CORES["verde_escuro"])))
    fig_patrimonio.update_layout(xaxis=dict(showgrid=False, showline=False, showticklabels=False, zeroline=False), yaxis=dict(showgrid=False, showline=False, showticklabels=False, zeroline=False), margin=dict(l=5, r=5, t=5, b=5), paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', showlegend=False)

    layout_dash_completo = [
        dbc.Row([
            dbc.Col(dbc.Card(dbc.CardBody([html.P("📈 Patrimônio Consolidado (B3)", className="text-muted mb-1", style={"fontSize": "13px"}), html.H3(patrimonio_formatado, style={"fontWeight": "bold", "color": CORES["verde_escuro"]}), dcc.Graph(figure=fig_patrimonio, config={"displayModeBar": False}, style={"height": "90px"})]), style={"borderRadius": "15px", "border": "none", "boxShadow": "0px 4px 10px rgba(0,0,0,0.05)", "height": "170px"}), width=4),
            dbc.Col(dbc.Card(dbc.CardBody([html.H6("Conceitos Básicos de Mercado", style={"fontWeight": "bold", "color": CORES["verde_escuro"], "marginBottom": "15px"}), dbc.Row([dbc.Col([html.Div(f"SELIC: {taxa_selic}", className="p-2 mb-1", style={"backgroundColor": CORES["fundo"], "borderRadius": "8px", "fontWeight": "bold", "color": CORES["verde_escuro"]}), html.Small("Taxa Básica", className="text-muted", style={"fontSize": "10px"})], width=4), dbc.Col([html.Div(f"IPCA: {taxa_ipca}", className="p-2 mb-1", style={"backgroundColor": CORES["fundo"], "borderRadius": "8px", "fontWeight": "bold", "color": CORES["verde_escuro"]}), html.Small("Inflação Oficial", className="text-muted", style={"fontSize": "10px"})], width=4), dbc.Col([html.Div(f"CDI: {taxa_cdi}", className="p-2 mb-1", style={"backgroundColor": CORES["fundo"], "borderRadius": "8px", "fontWeight": "bold", "color": CORES["verde_escuro"]}), html.Small("Certificado", className="text-muted", style={"fontSize": "10px"})], width=4)], className="text-center")]), style={"borderRadius": "15px", "border": "none", "boxShadow": "0px 4px 10px rgba(0,0,0,0.05)", "height": "170px"}), width=8)
        ], className="mb-4"),
        dbc.Row([
            dbc.Col(dbc.Card(dbc.CardBody([html.Div([html.H5("📊 Seus Ativos Integrados via API B3", style={"color": CORES["verde_escuro"], "fontWeight": "bold", "display": "inline-block"}), html.Span("Ambiente de Homologação Sandbox Ativo", className="badge bg-secondary float-end", style={"fontSize": "11px"})], className="mb-3"), dbc.Row([dbc.Col([html.H6("📈 Ações", style={"fontWeight": "bold", "color": "#2C3E50"}), html.Div(layout_acoes)], width=6, style={"borderRight": "1px solid #EAEAEA"}), dbc.Col([html.H6("🏢 Fundos Imobiliários (FIIs)", style={"fontWeight": "bold", "color": "#2C3E50"}, className="ps-3"), html.Div(layout_fiis)], width=6)])]), style={"borderRadius": "15px", "border": "none", "boxShadow": "0px 4px 10px rgba(0,0,0,0.05)"}), width=12)
        ])
    ]

    # TELA 2: METAS
    p_reserva = (res_at / res_me) * 100
    p_barra = min(100, p_reserva)
    txt_porcentagem = f"{p_reserva:.0f}% (R$ {res_at:,.2f})".replace(",", "X").replace(".", ",").replace("X", ".")
    txt_meta_final = f"Meta final: R$ {res_me:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

    layout_metas = [
        dbc.Card(dbc.CardBody([
            html.H4("🎯 Gestão Estatística de Metas", style={"fontWeight": "bold", "color": CORES["verde_escuro"], "marginBottom": "20px"}),
            html.P("Abaixo, configure o planejamento da sua reserva de segurança. Ajustes mudam as medalhas automaticamente.", className="text-muted small mb-4"),
            dbc.Row([
                dbc.Col([
                    html.Label("Valor Atual Guardado (R$):", style={"fontWeight": "500"}),
                    dcc.Input(id={"type": "dinamico-input", "index": "reserva-atual"}, type="number", value=res_at, className="form-control mb-3", style={"borderRadius": "8px", "height": "42px", "padding": "10px 12px", "lineHeight": "normal"}),
                    html.Label("Meta Final Objetivada (R$):", style={"fontWeight": "500"}),
                    dcc.Input(id={"type": "dinamico-input", "index": "reserva-meta"}, type="number", value=res_me, className="form-control", style={"borderRadius": "8px", "height": "42px", "padding": "10px 12px", "lineHeight": "normal"}),
                ], width=5),
                dbc.Col([
                    html.Div([html.Span("Progresso Geral Realizado", style={"fontWeight": "bold", "color": CORES["verde_escuro"]}), html.H3(txt_porcentagem, className="mt-2", style={"fontWeight": "bold", "color": CORES["verde_escuro"]})]),
                    dbc.Progress(value=p_barra, color="success", className="mt-3 mb-2", style={"height": "25px", "borderRadius": "8px"}),
                    html.H6(txt_meta_final, className="text-muted mt-3")
                ], width=7, className="ps-5 d-flex flex-column justify-content-center")
            ])
        ]), style={"borderRadius": "15px", "border": "none", "boxShadow": "0px 4px 10px rgba(0,0,0,0.05)", "padding": "25px"})
    ]

    # TELA 3: CONQUISTAS
    m, s = renderizar_medalhas_html(res_at, res_me, val_sim)
    layout_conquistas = [
        dbc.Card(dbc.CardBody([
            html.H4("🏆 Seus Troféus de Evolução", style={"fontWeight": "bold", "color": CORES["verde_escuro"], "marginBottom": "20px"}),
            html.P("Navegue pelas abas do EcoFinance para desbloquear todas as insígnias dinâmicas.", className="text-muted small mb-4"),
            html.Div(style={"maxHeight": "400px", "overflowY": "auto", "paddingRight": "10px"}, children=[
                dbc.Row([dbc.Col(html.Div(m[1], style=s[1], className="text-center p-3 mb-3"), width=4), dbc.Col(html.Div(m[2], style=s[2], className="text-center p-3 mb-3"), width=4), dbc.Col(html.Div(m[3], style=s[3], className="text-center p-3 mb-3"), width=4)]),
                dbc.Row([dbc.Col(html.Div(m[4], style=s[4], className="text-center p-3 mb-3"), width=4), dbc.Col(html.Div(m[5], style=s[5], className="text-center p-3 mb-3"), width=4), dbc.Col(html.Div(m[6], style=s[6], className="text-center p-3 mb-3"), width=4)]),
                dbc.Row([dbc.Col(html.Div(m[7], style=s[7], className="text-center p-3 mb-3"), width=4), dbc.Col(html.Div(m[8], style=s[8], className="text-center p-3 mb-3"), width=4), dbc.Col(html.Div(m[9], style=s[9], className="text-center p-3 mb-3"), width=4)]),
                dbc.Row([dbc.Col(html.Div(m[10], style=s[10], className="text-center p-3 mb-3"), width=4), dbc.Col(html.Div(m[11], style=s[11], className="text-center p-3 mb-3"), width=4), dbc.Col(html.Div(m[12], style=s[12], className="text-center p-3 mb-3"), width=4)]),
                dbc.Row([dbc.Col(html.Div(m[13], style=s[13], className="text-center p-3"), width=4), dbc.Col(html.Div(m[14], style=s[14], className="text-center p-3"), width=4), dbc.Col(html.Div(m[15], style=s[15], className="text-center p-3"), width=4)])
            ])
        ]), style={"borderRadius": "15px", "border": "none", "boxShadow": "0px 4px 10px rgba(0,0,0,0.05)"})
    ]

    # TELA 4: SIMULADOR AVANÇADO (ESTILO INVESTIDOR 10)
    t_fl = float(tax_sim) / 100
    
    if tip_calc == "milhao":
        titulo_calculadora = "🎯 Simulador: Rumo ao Primeiro Milhão"
        futuro_10 = val_sim * ((1 + t_fl) ** 10)
        futuro_20 = val_sim * ((1 + t_fl) ** 20)
        Falta_milhao = max(0, 1000000 - val_sim)
        
        texto_resultado_1 = f"Patrimônio em 10 anos: R$ {futuro_10:,.2f}"
        texto_resultado_2 = f"Patrimônio em 20 anos: R$ {futuro_20:,.2f}"
        texto_resultado_3 = f"Para o Milhão, faltam aportes de: R$ {Falta_milhao:,.2f}"
        valor_grafico_evoluido = futuro_10
        
    elif tip_calc == "bola_neve":
        titulo_calculadora = "❄️ Simulador: Viver de Renda (Bola de Neve)"
        taxa_mensal = t_fl / 12
        capital_necessario = (val_sim / taxa_mensal) if taxa_mensal > 0 else 0
        rendimento_estimado_ano = patrimonio_total * t_fl
        
        texto_resultado_1 = f"Sua Meta de Renda Mensal: R$ {val_sim:,.2f}"
        texto_resultado_2 = f"Capital necessário investido: R$ {capital_necessario:,.2f}"
        texto_resultado_3 = f"Sua carteira B3 atual gera aprox: R$ {rendimento_estimado_ano/12:,.2f}/mês"
        valor_grafico_evoluido = capital_necessario if capital_necessario < 1000000 else 500000
        
    else: 
        titulo_calculadora = "⚖️ Simulador: Juros Compostos Customizados"
        total_acumulado = val_sim * ((1 + t_fl) ** tem_sim)
        ganho_juros = max(0, total_acumulado - val_sim)
        
        texto_resultado_1 = f"Montante Final em {tem_sim} anos: R$ {total_acumulado:,.2f}"
        texto_resultado_2 = f"Total bruto aportado: R$ {val_sim:,.2f}"
        texto_resultado_3 = f"Total acumulado apenas em juros: R$ {ganho_juros:,.2f}"
        valor_grafico_evoluido = ganho_juros

    fig_rosca = go.Figure(data=[go.Pie(labels=['Investido', 'Evolução/Alvo'], values=[val_sim, valor_grafico_evoluido], hole=0.7, marker_colors=[CORES["sidebar_bg"], CORES["verde_escuro"]], textinfo='none')])
    fig_rosca.update_layout(margin=dict(l=0, r=0, t=0, b=0), showlegend=False, paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')

    layout_simular = [
        dbc.Card(dbc.CardBody([
            html.H4(titulo_calculadora, style={"fontWeight": "bold", "color": CORES["verde_escuro"], "marginBottom": "15px"}),
            html.P("Escolha o modelo matemático de simulação igual às ferramentas do Investidor 10.", className="text-muted small mb-4"),
            
            dbc.Row([
                dbc.Col([
                    html.Label("Selecione o Tipo de Cálculo:", style={"fontWeight": "600", "color": CORES["verde_escuro"]}),
                    dcc.Dropdown(
                        id={"type": "dinamico-select", "index": "tipo-calculo"},
                        options=[
                            {"label": "📊 Juros Compostos Puro", "value": "oportunidade"},
                            {"label": "🎯 Rumo ao Primeiro Milhão", "value": "milhao"},
                            {"label": "❄️ Meta Viver de Renda (Bola de Neve)", "value": "bola_neve"}
                        ],
                        value=tip_calc,
                        clearable=False,
                        className="mb-4"
                    )
                ], width=12)
            ]),
            
            dbc.Row([
                dbc.Col([
                    #Inputs com CSS calibrado (height: 42px, padding, lineHeight) para nunca cortar os números
                    html.Label("Valor de Aporte / Alvo (R$):", style={"fontWeight": "500"}),
                    dcc.Input(id={"type": "dinamico-input", "index": "valor-simulacao"}, type="number", value=val_sim, className="form-control mb-3", style={"borderRadius": "8px", "height": "42px", "padding": "10px 12px", "lineHeight": "normal"}),
                    
                    html.Label("Taxa de Juros Anual Desejada (%):", style={"fontWeight": "500"}),
                    dcc.Input(id={"type": "dinamico-input", "index": "taxa-simulacao"}, type="number", value=tax_sim, className="form-control mb-3", style={"borderRadius": "8px", "height": "42px", "padding": "10px 12px", "lineHeight": "normal"}),
                    
                    html.Label("Tempo de Investimento (Anos):", style={"fontWeight": "500"}),
                    dcc.Input(id={"type": "dinamico-input", "index": "tempo-simulacao"}, type="number", value=tem_sim, className="form-control mb-4", style={"borderRadius": "8px", "height": "42px", "padding": "10px 12px", "lineHeight": "normal"}),
                    
                    html.Div(texto_resultado_1.replace(",", "X").replace(".", ",").replace("X", "."), className="p-3 mb-2", style={"fontWeight": "bold", "backgroundColor": "#F8F9FA", "borderRadius": "8px", "fontSize": "14px"}),
                    html.Div(texto_resultado_2.replace(",", "X").replace(".", ",").replace("X", "."), className="p-3 mb-2", style={"fontWeight": "bold", "backgroundColor": "#F8F9FA", "borderRadius": "8px", "fontSize": "14px"}),
                    html.Div(texto_resultado_3.replace(",", "X").replace(".", ",").replace("X", "."), className="p-3 mb-2", style={"fontWeight": "bold", "backgroundColor": "#F8F9FA", "borderRadius": "8px", "fontSize": "14px"}),
                ], width=6),
                dbc.Col([dcc.Graph(figure=fig_rosca, config={"displayModeBar": False}, style={"height": "320px"})], width=6)
            ])
        ]), style={"borderRadius": "15px", "border": "none", "boxShadow": "0px 4px 10px rgba(0,0,0,0.05)"})
    ]

    if aba_ativa == "metas": conteudo_retorno = layout_metas
    elif aba_ativa == "conquistas": conteudo_retorno = layout_conquistas
    elif aba_ativa == "simular": conteudo_retorno = layout_simular
    else: conteudo_retorno = layout_dash_completo

    return conteudo_retorno, s_dash, c_dash, s_metas, c_metas, s_conq, c_conq, s_sim, c_sim, saudacao, perfil

if __name__ == '__main__':
    app.run(debug=True)