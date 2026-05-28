import dash
from dash import html, dcc, Input, Output, State, ALL
import dash_bootstrap_components as dbc
import requests
import plotly.graph_objects as go
import re

# =-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=
# 1. PALETA DE CORES PREMIUM (ESTILO FINTECH)
# =-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=
PALETAS = {
    "claro": {
        "fundo": "#F8F9FA",          
        "card_bg": "#FFFFFF",
        "texto_principal": "#1A1D20",
        "texto_mutado": "#6C757D",
        "marca": "#0E7A43",          
        "sidebar_bg": "#FFFFFF",
        "borda": "#E9ECEF",
        "sombra": "0 1px 3px rgba(0,0,0,0.02), 0 8px 16px rgba(0,0,0,0.04)"
    },
    "escuro": {
        "fundo": "#0A0C0E",          
        "card_bg": "#14171A",
        "texto_principal": "#F1F3F5",
        "texto_mutado": "#868E96",
        "marca": "#22C55E",          
        "sidebar_bg": "#14171A",
        "borda": "#212529",
        "sombra": "none"
    }
}

# Estado inicial com valores numéricos zerados pronto para o backend
ESTADO_GLOBAL = {
    "reserva_atual": 0.00,
    "reserva_meta": 0.00,
    "valor_simulado": 0.00,
    "taxa_simulada": 0.00,          
    "tempo_simulado": 0,            
    "tipo_calculo": "oportunidade",
    "tema": "claro",
    "usuarios_cadastrados": {
        "artur@ecofinance.com": {"nome": "Artur Lyra", "senha": "123", "cpf": "000.000.000-00", "role": "admin"},
        "cliente@teste.com": {"nome": "Lucas Silva", "senha": "123", "cpf": "111.111.111-11", "role": "cliente"}
    }
}

# =-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=
# 2. FUNÇÕES DE SUPORTE E APIS
# =-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=
def formatar_brl(valor):
    if valor is None or valor == 0: return "R$ 0,00"
    return f"R$ {valor:,.2f}".replace(",", "v").replace(".", ",").replace("v", ".")

def buscar_taxas_macro():
    try:
        url = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.432/dados/ultimos/1?formato=json"
        resposta = requests.get(url, timeout=3).json()
        selic = float(resposta[0]['valor'])
        return f"{selic:.2f}%", f"{(selic - 0.10):.2f}%"
    except Exception:
        return "0,00%", "0,00%"

def buscar_ipca_atual():
    try:
        url = "https://servicodados.ibge.gov.br/api/v3/agregados/1737/periodos/-12/variaveis/2265?localidades=BR"
        resposta = requests.get(url, timeout=3).json()
        ultimo_mes = list(resposta[0]['resultados'][0]['series'][0]['serie'].values())[-1]
        return f"{float(ultimo_mes):.2f}%"
    except Exception:
        return "0,00%"

def puxar_carteira_b3_mock():
    return {
        "acoes": [],
        "fiis": []
    }

taxa_selic, taxa_cdi = buscar_taxas_macro()
taxa_ipca = buscar_ipca_atual()

# =-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=
# 3. LAYOUT DO APLICATIVO
# =-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP], suppress_callback_exceptions=True)

app.index_string = '''
<!DOCTYPE html>
<html>
    <head>
        {%metas%}
        <title>{%title%}</title>
        {%favicon%}
        {%css%}
        <style>
            input, button, select, textarea {
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif !important;
            }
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

app.layout = html.Div(
    id="container-principal-app",
    style={"fontFamily": "-apple-system, BlinkMacSystemFont, sans-serif", "minHeight": "100vh", "display": "flex", "backgroundColor": "#F8F9FA"},
    children=[
        dcc.Store(id="dados-usuario-sessao", storage_type="session"),
        dcc.Store(id="aba-ativa-store", data="dash"),
        
        # MODAL DE LOGIN
        dbc.Modal(
            id="modal-login", is_open=True, keyboard=False, backdrop="static", centered=True,
            children=[
                dbc.ModalBody([
                    html.Div([
                        html.H4("EcoFinance", className="text-center mb-4", style={"fontWeight": "700", "letterSpacing": "-0.5px", "color": "#1A1D20"}),
                        dbc.Tabs([
                            dbc.Tab(label="Login", tab_id="aba-entrar-login", children=[
                                html.Div([
                                    dcc.Input(id="login-email", type="email", placeholder="E-mail", className="form-control my-3", style={"borderRadius": "6px", "height": "40px", "padding": "8px 12px"}),
                                    dcc.Input(id="login-senha-campo", type="password", placeholder="Senha", className="form-control mb-4", style={"borderRadius": "6px", "height": "40px", "padding": "8px 12px"}),
                                    dbc.Button("Entrar", id="btn-executar-login", color="success", className="w-100", style={"borderRadius": "6px", "fontWeight": "600", "backgroundColor": "#0E7A43", "border": "none", "height": "40px"})
                                ])
                            ]),
                            dbc.Tab(label="Criar conta", tab_id="aba-criar-cadastro", children=[
                                html.Div([
                                    dcc.Input(id="cadastro-nome", type="text", placeholder="Nome completo", className="form-control my-2", style={"borderRadius": "6px", "height": "40px", "padding": "8px 12px"}),
                                    dcc.Input(id="cadastro-cpf", type="text", placeholder="CPF", maxLength=14, className="form-control mb-2", style={"borderRadius": "6px", "height": "40px", "padding": "8px 12px"}),
                                    dcc.Input(id="cadastro-email", type="email", placeholder="E-mail", className="form-control mb-2", style={"borderRadius": "6px", "height": "40px", "padding": "8px 12px"}),
                                    dcc.Input(id="cadastro-senha", type="password", placeholder="Senha de acesso", className="form-control mb-4", style={"borderRadius": "6px", "height": "40px", "padding": "8px 12px"}),
                                    dbc.Button("Cadastrar", id="btn-executar-cadastro", color="dark", className="w-100", style={"borderRadius": "6px", "fontWeight": "600", "height": "40px"})
                                ])
                            ]),
                        ], id="abas-autenticacao-controle", active_tab="aba-entrar-login", className="nav-justified"),
                        html.Div(id="mensagem-status-autenticacao", className="text-center small mt-3")
                    ], className="p-3")
                ])
            ], style={"border": "none"}
        ),

        # SIDEBAR ESQUERDA (Aumentada para 300px para comportar a logo em tamanho máximo)
        html.Div(
            id="sidebar-esquerda",
            style={"width": "300px", "borderRight": "1px solid #E9ECEF", "padding": "32px 24px", "display": "flex", "flexDirection": "column", "justifyContent": "space-between", "backgroundColor": "#FFFFFF"},
            children=[
                html.Div([
                    # LOGO MASTER (Fixada em 100px de altura)
                    html.Div(
                        html.Img(
                            src="/assets/logo.png", 
                            id="logo-imagem-png",
                            style={"height": "100px", "width": "100%", "objectFit": "contain", "objectPosition": "left center"}
                        ), 
                        style={"marginBottom": "32px"}
                    ),
                    html.Div(id="botoes-sidebar-container")
                ]),
                html.Div([
                    dbc.Button("Modo Escuro", id="btn-alternar-tema", size="sm", color="link", className="text-decoration-none p-0 mb-3 text-muted", style={"fontSize": "13px"}),
                    html.Div(id="perfil-usuario-topo", style={"fontSize": "13px", "fontWeight": "500", "color": "#6C757D"})
                ])
            ]
        ),

        # PAINEL DE CONTEÚDO
        html.Div(
            style={"flex": "1", "padding": "40px", "overflowY": "auto"},
            children=[
                html.H3(id="boas-vindas-principal", style={"fontWeight": "700", "letterSpacing": "-0.5px", "marginBottom": "32px", "color": "#1A1D20"}),
                html.Div(id="conteudo-dinamico-abas")
            ]
        )
    ]
)

# =-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=
# 4. CALLBACKS E LÓGICA DE NAVEGAÇÃO
# =-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=
@app.callback(Output("cadastro-cpf", "value"), [Input("cadastro-cpf", "value")])
def aplicar_mascara_cpf(texto_cpf):
    if not texto_cpf: return ""
    apenas_numeros = re.sub(r"\D", "", texto_cpf)
    if len(apenas_numeros) <= 3: return apenas_numeros
    elif len(apenas_numeros) <= 6: return f"{apenas_numeros[:3]}.{apenas_numeros[3:]}"
    elif len(apenas_numeros) <= 9: return f"{apenas_numeros[:3]}.{apenas_numeros[3:6]}.{apenas_numeros[6:]}"
    else: return f"{apenas_numeros[:3]}.{apenas_numeros[3:6]}.{apenas_numeros[6:9]}-{apenas_numeros[9:11]}"

@app.callback(
    [Output("modal-login", "is_open"), Output("mensagem-status-autenticacao", "children"), Output("mensagem-status-autenticacao", "className"), Output("dados-usuario-sessao", "data")],
    [Input("btn-executar-login", "n_clicks"), Input("btn-executar-cadastro", "n_clicks"), Input({"type": "nav-btn", "index": ALL}, "n_clicks")],
    [State("login-email", "value"), State("login-senha-campo", "value"), State("cadastro-nome", "value"), State("cadastro-cpf", "value"), State("cadastro-email", "value"), State("cadastro-senha", "value"), State("dados-usuario-sessao", "data")]
)
def processar_autenticacao(n_login, n_cadastro, n_sidebar_clicks, l_email, l_senha, c_nome, c_cpf, c_email, c_senha, sessao_atual):
    ctx = dash.callback_context
    if not ctx.triggered: return True, "", "", None
    gatilho = ctx.triggered[0]["prop_id"]
    
    if "logout" in gatilho: return True, "Sessão encerrada.", "text-muted", None
    if "nav-btn" in gatilho: return (True if sessao_atual is None else False), dash.no_update, dash.no_update, sessao_atual
        
    gatilho_id = gatilho.split(".")[0]
    if gatilho_id == "btn-executar-login":
        if l_email in ESTADO_GLOBAL["usuarios_cadastrados"] and ESTADO_GLOBAL["usuarios_cadastrados"][l_email]["senha"] == l_senha:
            user_info = ESTADO_GLOBAL["usuarios_cadastrados"][l_email]
            return False, "", "", {"nome": user_info["nome"], "role": user_info["role"]}
        return True, "Credenciais inválidas.", "text-danger", None

    if gatilho_id == "btn-executar-cadastro":
        if not (c_nome and c_cpf and c_email and c_senha): return True, "Preencha todos os campos.", "text-danger", None
        ESTADO_GLOBAL["usuarios_cadastrados"][c_email] = {"nome": c_nome, "senha": c_senha, "cpf": c_cpf, "role": "cliente"}
        return True, "Conta criada! Faça o login.", "text-success", None
    return True, "", "", None

@app.callback(
    Output("aba-ativa-store", "data"), 
    [Input({"type": "nav-btn", "index": ALL}, "n_clicks")], 
    [State("aba-ativa-store", "data")]
)
def alternar_abas_dinamicas(n_clicks_list, aba_atual):
    ctx = dash.callback_context
    if not ctx.triggered: return aba_atual
    
    val_disparo = ctx.triggered[0]["value"]
    if val_disparo is None or val_disparo == 0:
        return aba_atual
        
    prop_id = ctx.triggered[0]["prop_id"]
    if "index" in prop_id:
        aba_clicada = re.search(r'"index":"([^"]+)"', prop_id).group(1)
        return aba_atual if aba_clicada == "logout" else aba_clicada
    return aba_atual

@app.callback(
    [Output("conteudo-dinamico-abas", "children"), Output("botoes-sidebar-container", "children"), Output("boas-vindas-principal", "children"), Output("perfil-usuario-topo", "children"), Output("container-principal-app", "style"), Output("logo-imagem-png", "style"), Output("boas-vindas-principal", "style"), Output("perfil-usuario-topo", "style"), Output("sidebar-esquerda", "style"), Output("btn-alternar-tema", "children")],
    [Input("aba-ativa-store", "data"), Input("dados-usuario-sessao", "data"), Input({"type": "dinamico-input", "index": ALL}, "value"), Input({"type": "dinamico-select", "index": ALL}, "value"), Input("btn-alternar-tema", "n_clicks")]
)
def renderizar_painel_unificado_final(aba_ativa, dados_sessao, valores_dinamicos, selecoes_dinamicas, n_clicks_tema):
    tema_ativo = ESTADO_GLOBAL["tema"]
    if dados_sessao is None:
        return html.Div(), [], "", "", {"backgroundColor": "#F8F9FA", "minHeight": "100vh", "display": "flex"}, {"height": "100px", "width": "100%", "objectFit": "contain", "objectPosition": "left center"}, {"fontWeight": "700", "color": "#1A1D20"}, {"color": "#6C757D"}, {"width": "300px", "borderRight": "1px solid #E9ECEF", "padding": "32px 24px", "backgroundColor": "#FFFFFF"}, "Modo Escuro"

    ctx = dash.callback_context
    if ctx.triggered:
        prop_id = ctx.triggered[0]["prop_id"]
        val_gatilho = ctx.triggered[0]["value"]
        if "btn-alternar-tema" in prop_id:
            ESTADO_GLOBAL["tema"] = "escuro" if tema_ativo == "claro" else "claro"
            tema_ativo = ESTADO_GLOBAL["tema"]
        elif val_gatilho not in [None, ""]: 
            try:
                if "reserva-atual" in prop_id: ESTADO_GLOBAL["reserva_atual"] = float(val_gatilho)
                elif "reserva-meta" in prop_id: ESTADO_GLOBAL["reserva_meta"] = float(val_gatilho)
                elif "valor-simulacao" in prop_id: ESTADO_GLOBAL["valor_simulado"] = float(val_gatilho)
                elif "taxa-simulacao" in prop_id: ESTADO_GLOBAL["taxa_simulada"] = float(val_gatilho)
                elif "tempo-simulacao" in prop_id: ESTADO_GLOBAL["tempo_simulado"] = int(val_gatilho)
                elif "tipo-calculo" in prop_id: ESTADO_GLOBAL["tipo_calculo"] = val_gatilho
            except ValueError: pass

    CORES = PALETAS[tema_ativo]
    role_usuario = dados_sessao.get("role", "cliente")
    
    def gen_btn_style(ativo):
        return {
            "width": "100%", "textAlign": "left", "padding": "10px 16px", "borderRadius": "6px",
            "border": "none", "fontSize": "14px", "fontWeight": "500", "marginBottom": "4px",
            "backgroundColor": CORES["fundo"] if ativo else "transparent",
            "color": CORES["marca"] if ativo else CORES["texto_principal"]
        }

    botoes_sidebar = [
        html.Button("Visão Geral", id={"type": "nav-btn", "index": "dash"}, style=gen_btn_style(aba_ativa == "dash")),
        html.Button("Metas de Reserva", id={"type": "nav-btn", "index": "metas"}, style=gen_btn_style(aba_ativa == "metas")),
        html.Button("Simulador de Juros", id={"type": "nav-btn", "index": "simular"}, style=gen_btn_style(aba_ativa == "simular")),
    ]
    if role_usuario == "admin":
        botoes_sidebar.append(html.Button("Painel Admin", id={"type": "nav-btn", "index": "admin_panel"}, style=gen_btn_style(aba_ativa == "admin_panel")))
    botoes_sidebar.append(html.Button("Sair", id={"type": "nav-btn", "index": "logout"}, style=gen_btn_style(False), className="mt-4 opacity-50 btn-link text-decoration-none"))

    ESTILO_CARD = {"borderRadius": "8px", "border": f"1px solid {CORES['borda']}", "boxShadow": CORES["sombra"], "backgroundColor": CORES["card_bg"], "padding": "24px", "marginBottom": "24px"}
    
    ESTILO_INPUT_INPUT = {
        "borderRadius": "6px", 
        "height": "40px", 
        "padding": "8px 12px", 
        "backgroundColor": CORES["card_bg"], 
        "color": CORES["texto_principal"], 
        "border": f"1px solid {CORES['borda']}",
        "fontFamily": "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif",
        "fontSize": "15px"
    }

    # --- TELA 1: DASHBOARD ---
    carteira = puxar_carteira_b3_mock()
    patrimonio_total = sum(i["quantidade"] * i["cotacao"] for i in carteira["acoes"]) + sum(i["quantidade"] * i["cotacao"] for i in carteira["fiis"])
    
    fig_patrimonio = go.Figure(go.Scatter(x=["Jan", "Fev", "Mar", "Abr", "Mai"], y=[0, 0, 0, 0, 0], mode='lines', line=dict(color=CORES["marca"], width=2.5)))
    fig_patrimonio.update_layout(xaxis=dict(visible=False), yaxis=dict(visible=False), margin=dict(l=0,r=0,t=0,b=0), paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', height=60)

    layout_dash_completo = [
        dbc.Row([
            dbc.Col(html.Div([
                html.P("Patrimônio total sob gestão", style={"color": CORES["texto_mutado"], "fontSize": "13px", "marginBottom": "4px"}),
                html.H3(formatar_brl(patrimonio_total), style={"fontWeight": "700", "color": CORES["texto_principal"]}),
                dcc.Graph(figure=fig_patrimonio, config={"displayModeBar": False})
            ], style=ESTILO_CARD), width=4),
            dbc.Col(html.Div([
                html.P("Índices macroeconômicos", style={"color": CORES["texto_mutado"], "fontSize": "13px", "marginBottom": "16px"}),
                dbc.Row([
                    dbc.Col([html.H5(taxa_selic, style={"fontWeight": "600"}), html.Small("SELIC", style={"color": CORES["texto_mutado"]})]),
                    dbc.Col([html.H5(taxa_cdi, style={"fontWeight": "600"}), html.Small("CDI", style={"color": CORES["texto_mutado"]})]),
                    dbc.Col([html.H5(taxa_ipca, style={"fontWeight": "600"}), html.Small("IPCA (12m)", style={"color": CORES["texto_mutado"]})]),
                ])
            ], style=ESTILO_CARD), width=8)
        ]),
        html.Div([
            html.H6("Ativos custodiados", style={"fontWeight": "600", "marginBottom": "20px"}),
            dbc.Row([
                dbc.Col([
                    html.Small("Ações", style={"color": CORES["texto_mutado"], "fontWeight": "600"}),
                    html.Div([html.Span("Nenhum ativo listado", className="text-muted small")] if not carteira["acoes"] else [], className="mt-2")
                ], width=6),
                dbc.Col([
                    html.Small("Fundos Imobiliários", style={"color": CORES["texto_mutado"], "fontWeight": "600"}),
                    html.Div([html.Span("Nenhum ativo listado", className="text-muted small")] if not carteira["fiis"] else [], className="mt-2")
                ], width=6)
            ])
        ], style=ESTILO_CARD)
    ]

    # --- TELA 2: METAS ---
    res_at, res_me = ESTADO_GLOBAL["reserva_atual"], ESTADO_GLOBAL["reserva_meta"]
    p_barra = min(100, (res_at / res_me) * 100 if res_me > 0 else 0)
    layout_metas = [
        html.Div([
            html.H5("Planejamento de Reserva de Emergência", style={"fontWeight": "600", "marginBottom": "24px"}),
            dbc.Row([
                dbc.Col([
                    html.Label("Valor atual em conta", style={"fontSize": "13px", "color": CORES["texto_mutado"]}),
                    dcc.Input(id={"type": "dinamico-input", "index": "reserva-atual"}, type="number", value=res_at, className="form-control mb-3", style=ESTILO_INPUT_INPUT),
                    html.Label("Meta final objetivada", style={"fontSize": "13px", "color": CORES["texto_mutado"]}),
                    dcc.Input(id={"type": "dinamico-input", "index": "reserva-meta"}, type="number", value=res_me, className="form-control", style=ESTILO_INPUT_INPUT)
                ], width=5),
                dbc.Col([
                    html.Small("Evolução da Meta", style={"color": CORES["texto_mutado"]}),
                    html.H3(f"{p_barra:.1f}% concluído", style={"fontWeight": "700", "color": CORES["marca"], "marginTop": "8px"}),
                    dbc.Progress(value=p_barra, color="success", style={"height": "8px", "borderRadius": "4px", "marginTop": "16px"}),
                    html.Small(f"Alvo final: {formatar_brl(res_me)}", style={"color": CORES["texto_mutado"], "display": "block", "marginTop": "12px"})
                ], width=7, className="ps-5")
            ])
        ], style=ESTILO_CARD)
    ]

    # --- TELA 3: SIMULADOR ---
    val_sim, tax_sim, tem_sim, tip_calc = ESTADO_GLOBAL["valor_simulado"], ESTADO_GLOBAL["taxa_simulada"], ESTADO_GLOBAL["tempo_simulado"], ESTADO_GLOBAL["tipo_calculo"]
    t_fl = float(tax_sim) / 100 if tax_sim > 0 else 0
    total_acumulado = val_sim * ((1 + t_fl) ** tem_sim) if val_sim > 0 else 0
    
    fig_rosca = go.Figure(data=[go.Pie(labels=['Aporte', 'Juros'], values=[val_sim, max(0, total_acumulado-val_sim)], hole=0.7, marker_colors=[CORES["borda"], CORES["marca"]], textinfo='none')])
    fig_rosca.update_layout(margin=dict(l=0,r=0,t=0,b=0), showlegend=False, paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', height=220)

    layout_simular = [
        html.Div([
            html.H5("Simulação de Longo Prazo", style={"fontWeight": "600", "marginBottom": "24px"}),
            dbc.Row([
                dbc.Col([
                    html.Label("Valor investido inicial", style={"fontSize": "13px", "color": CORES["texto_mutado"]}),
                    dcc.Input(id={"type": "dinamico-input", "index": "valor-simulacao"}, type="number", value=val_sim, className="form-control mb-3", style=ESTILO_INPUT_INPUT),
                    html.Label("Taxa anual estimada (%)", style={"fontSize": "13px", "color": CORES["texto_mutado"]}),
                    dcc.Input(id={"type": "dinamico-input", "index": "taxa-simulacao"}, type="number", value=tax_sim, className="form-control mb-3", style=ESTILO_INPUT_INPUT),
                    html.Label("Período (Anos)", style={"fontSize": "13px", "color": CORES["texto_mutado"]}),
                    dcc.Input(id={"type": "dinamico-input", "index": "tempo-simulacao"}, type="number", value=tem_sim, className="form-control mb-4", style=ESTILO_INPUT_INPUT),
                ], width=5),
                dbc.Col([
                    html.Div([
                        html.Small("Montante bruto estimado", style={"color": CORES["texto_mutado"]}),
                        html.H4(formatar_brl(total_acumulado), style={"fontWeight": "700", "color": CORES["texto_principal"]}),
                        html.Small(f"Total bruto em juros: {formatar_brl(max(0, total_acumulado-val_sim))}", style={"color": CORES["texto_mutado"]})
                    ], className="mb-3 text-center"),
                    dcc.Graph(figure=fig_rosca, config={"displayModeBar": False})
                ], width=7)
            ])
        ], style=ESTILO_CARD)
    ]

    # --- TELA 4: ADMIN ---
    layout_admin_panel = html.Div([
        html.H5("Controle de Acessos", style={"fontWeight": "600", "marginBottom": "20px"}),
        dbc.Table([
            html.Thead(html.Tr([html.Th("Nome"), html.Th("E-mail"), html.Th("Permissão")])),
            html.Tbody([html.Tr([html.Td(u["nome"]), html.Td(k), html.Td(u["role"].upper())]) for k, u in ESTADO_GLOBAL["usuarios_cadastrados"].items()])
        ], style={"fontSize": "14px"}, borderless=True, hover=True)
    ], style=ESTILO_CARD)

    if aba_ativa == "admin_panel" and role_usuario == "admin": conteudo_retorno = layout_admin_panel
    elif aba_ativa == "metas": conteudo_retorno = layout_metas
    elif aba_ativa == "simular": conteudo_retorno = layout_simular
    else: conteudo_retorno = layout_dash_completo

    st_container = {"backgroundColor": CORES["fundo"], "color": CORES["texto_principal"], "fontFamily": "-apple-system, BlinkMacSystemFont, sans-serif", "minHeight": "100vh", "display": "flex", "transition": "background-color 0.2s ease"}
    st_sidebar = {"width": "300px", "borderRight": f"1px solid {CORES['borda']}", "backgroundColor": CORES["sidebar_bg"], "padding": "32px 24px", "display": "flex", "flexDirection": "column", "justifyContent": "space-between", "transition": "background-color 0.2s ease"}
    st_welcome = {"fontWeight": "700", "color": CORES["texto_principal"], "letterSpacing": "-0.5px", "marginBottom": "32px"}
    st_perfil = {"color": CORES["texto_mutado"], "fontSize": "13px"}
    
    # Altura de 100px integrada ao callback reativo
    estilo_imagem_png = {"height": "100px", "width": "100%", "objectFit": "contain", "objectPosition": "left center", "opacity": "1.0" if tema_ativo == "claro" else "0.85"}
    txt_btn_tema = "Modo Claro" if tema_ativo == "escuro" else "Modo Escuro"

    return (
        conteudo_retorno, botoes_sidebar, f"Olá, {dados_sessao.get('nome','').split()[0]}",
        f"{dados_sessao.get('nome')} • {role_usuario.upper()}", st_container, estilo_imagem_png,
        st_welcome, st_perfil, st_sidebar, txt_btn_tema
    )

if __name__ == '__main__':
    app.run(debug=True)