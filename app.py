import dash
from dash import html, dcc, Input, Output, State, ALL, MATCH
import dash_bootstrap_components as dbc
import requests
import plotly.graph_objects as go
import re

# =-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=
# 1. DICIONÁRIOS DE PALETAS DE CORES
# =-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=

PALETAS = {
    "claro": {
        "fundo": "#E2F5E9",
        "card_bg": "#FFFFFF",
        "texto_principal": "#111111",
        "texto_mutado": "#6C757D",
        "verde_escuro": "#1E4620",
        "sidebar_bg": "#C3ebd4",
        "borda_card": "none",
        "card_box_shadow": "0px 4px 10px rgba(0,0,0,0.05)",
        "input_bg": "#FFFFFF"
    },
    "escuro": {
        "fundo": "#121212",
        "card_bg": "#1E1E1E",
        "texto_principal": "#E0E0E0",
        "texto_mutado": "#A0A0A0",
        "verde_escuro": "#4CAF50",
        "sidebar_bg": "#252525",
        "borda_card": "1px solid #2C2C2C",
        "card_box_shadow": "none",
        "input_bg": "#2A2A2A"
    }
}

ESTADO_GLOBAL = {
    "reserva_atual": 2896.00,
    "reserva_meta": 10000.00,
    "valor_simulado": 4000.00,
    "taxa_simulada": 10.50,          
    "tempo_simulado": 10,            
    "tipo_calculo": "oportunidade",
    "tema": "claro",
    "usuarios_cadastrados": {
        "artur@ecofinance.com": {"nome": "Artur Lyra", "senha": "123", "cpf": "000.000.000-00", "role": "admin"},
        "cliente@teste.com": {"nome": "Lucas Silva", "senha": "123", "cpf": "111.111.111-11", "role": "cliente"}
    }
}

# =-=-=-=-=-=-=-=-=-=-=-=-=-=-=
# 2. FUNÇÕES DE BACKEND (APIs)
# =-=-=-=-=-=-=-=-=-=-=-=-=-=-=

def formatar_brl(valor):
    if valor is None:
        return "R$ 0,00"
    string_base = f"{valor:,.2f}"
    pt_br = string_base.replace(",", "v").replace(".", ",").replace("v", ".")
    return f"R$ {pt_br}"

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

def renderizar_medalhas_html(res_at, res_me, val_sim):
    porcentagem = (res_at / res_me) * 100 if res_me > 0 else 0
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

taxa_selic, taxa_cdi = buscar_taxas_macro()
taxa_ipca = buscar_ipca_atual()

meses_historico = ["Jan", "Fev", "Mar", "Abr", "Mai"]
valores_historico = [4500, 5200, 5800, 6100, 6720]

# =-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=
# 3. CONFIGURAÇÃO E LAYOUT DO APP
# =-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=

app = dash.Dash(
    __name__, 
    external_stylesheets=[dbc.themes.BOOTSTRAP],
    suppress_callback_exceptions=True,
    assets_folder='assets'
)

app.layout = dbc.Container(
    id="container-principal-app",
    fluid=True,
    children=[
        
        dcc.Store(id="dados-usuario-sessao", storage_type="session"),
        dcc.Store(id="aba-ativa-store", data="dash"), 
        
        # MODAL DE LOGIN / CADASTRO
        dbc.Modal(
            id="modal-login",
            is_open=True,              
            keyboard=False,           
            backdrop="static",        
            centered=True,            
            children=[
                dbc.ModalBody([
                    html.Div([
                        html.H3("🌱 EcoFinance", className="text-center", style={"color": "#1E4620", "fontWeight": "bold", "marginBottom": "20px"}),
                        
                        dbc.Tabs([
                            dbc.Tab(label="Entrar (Login)", tab_id="aba-entrar-login", children=[
                                html.Div([
                                    html.Label("E-mail", className="text-start d-block small mb-1 mt-3", style={"fontWeight": "500"}),
                                    dcc.Input(id="login-email", type="email", placeholder="artur@ecofinance.com", className="form-control mb-2", style={"borderRadius": "8px", "height": "38px"}),
                                    
                                    html.Label("Senha", className="text-start d-block small mb-1", style={"fontWeight": "500"}),
                                    dcc.Input(id="login-senha-campo", type="password", placeholder="••••••••", className="form-control mb-4", style={"borderRadius": "8px", "height": "38px"}),
                                    
                                    dbc.Button("Acessar Minha Conta", id="btn-executar-login", color="success", className="w-100 p-2", style={"backgroundColor": "#1E4620", "border": "none", "borderRadius": "8px", "fontWeight": "bold"})
                                ])
                            ]),
                            dbc.Tab(label="Criar Conta (Cadastro)", tab_id="aba-criar-cadastro", children=[
                                html.Div([
                                    html.Label("Nome Completo", className="text-start d-block small mb-1 mt-3", style={"fontWeight": "500"}),
                                    dcc.Input(id="cadastro-nome", type="text", placeholder="Digite seu nome completo", className="form-control mb-2", style={"borderRadius": "8px", "height": "38px"}),
                                    
                                    html.Label("CPF", className="text-start d-block small mb-1", style={"fontWeight": "500"}),
                                    dcc.Input(id="cadastro-cpf", type="text", placeholder="000.000.000-00", maxLength=14, className="form-control mb-2", style={"borderRadius": "8px", "height": "38px"}),

                                    html.Label("E-mail", className="text-start d-block small mb-1", style={"fontWeight": "500"}),
                                    dcc.Input(id="cadastro-email", type="email", placeholder="exemplo@ecofinance.com", className="form-control mb-2", style={"borderRadius": "8px", "height": "38px"}),
                                    
                                    html.Label("Senha de Acesso", className="text-start d-block small mb-1", style={"fontWeight": "500"}),
                                    dcc.Input(id="cadastro-senha", type="password", placeholder="Crie uma senha", className="form-control mb-4", style={"borderRadius": "8px", "height": "38px"}),
                                    
                                    dbc.Button("Finalizar Meu Cadastro", id="btn-executar-cadastro", color="primary", className="w-100 p-2", style={"borderRadius": "8px", "fontWeight": "bold"})
                                ])
                            ]),
                        ], id="abas-autenticacao-controle", active_tab="aba-entrar-login"),
                        
                        html.Div(id="mensagem-status-autenticacao", className="text-center small mt-3", style={"fontWeight": "500"}),
                    ], className="p-2")
                ])
            ],
            style={"boxShadow": "0px 10px 30px rgba(0,0,0,0.15)", "borderRadius": "15px"}
        ),

        # LINHA DO CABEÇALHO
        dbc.Row(
            align="center",
            className="mb-4 pt-3",
            children=[
                dbc.Col(html.H4("🌱 EcoFinance", id="logo-texto", style={"fontWeight": "bold"}), width=3),
                dbc.Col(html.H2(id="boas-vindas-principal", className="text-center"), width=6),
                dbc.Col(
                    html.Div([
                        dbc.Button("☀️ Modo Claro", id="btn-alternar-tema", size="sm", className="me-3", color="secondary", outline=True, style={"borderRadius": "20px", "fontWeight": "bold"}),
                        html.Span(id="perfil-usuario-topo", className="align-middle")
                    ], className="text-end d-flex align-items-center justify-content-end"), 
                    width=3
                ),
            ]
        ),
        
        # CORPO PRINCIPAL
        dbc.Row([
            dbc.Col(
                width=11,
                id="conteudo-dinamico-abas"
            ),
            
            # NAV BAR DA DIREITA
            dbc.Col(
                width=1,
                id="sidebar-direita",
                style={"borderRadius": "15px", "minHeight": "70vh", "padding": "15px 5px", "transition": "background-color 0.3s ease"},
                children=[
                    html.Div(id="botoes-sidebar-container", className="text-center")
                ]
            )
        ])
    ],
    style={"transition": "background-color 0.3s ease", "minHeight": "100vh", "padding": "20px"}
)

# =-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=
# 4. INTERATIVIDADE E SISTEMA DE CRUZA DE DADOS
# =-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=

@app.callback(
    Output("cadastro-cpf", "value"),
    [Input("cadastro-cpf", "value")]
)
def aplicar_mascara_cpf(texto_cpf):
    if not texto_cpf: return ""
    apenas_numeros = re.sub(r"\D", "", texto_cpf)
    if len(apenas_numeros) <= 3: return apenas_numeros
    elif len(apenas_numeros) <= 6: return f"{apenas_numeros[:3]}.{apenas_numeros[3:]}"
    elif len(apenas_numeros) <= 9: return f"{apenas_numeros[:3]}.{apenas_numeros[3:6]}.{apenas_numeros[6:]}"
    else: return f"{apenas_numeros[:3]}.{apenas_numeros[3:6]}.{apenas_numeros[6:9]}-{apenas_numeros[9:11]}"

# FILTRAGEM INTELIGENTE DE GATILHOS: Impede que cliques de abas normais reiniciem o login
@app.callback(
    [Output("modal-login", "is_open"), 
     Output("mensagem-status-autenticacao", "children"), 
     Output("mensagem-status-autenticacao", "className"),
     Output("dados-usuario-sessao", "data")],
    [Input("btn-executar-login", "n_clicks"),
     Input("btn-executar-cadastro", "n_clicks"),
     Input({"type": "nav-btn", "index": ALL}, "n_clicks")],
    [State("login-email", "value"), State("login-senha-campo", "value"),
     State("cadastro-nome", "value"), State("cadastro-cpf", "value"), State("cadastro-email", "value"), State("cadastro-senha", "value"),
     State("dados-usuario-sessao", "data")] # Mantém o estado atual estável
)
def processar_autenticacao(n_login, n_cadastro, n_sidebar_clicks, l_email, l_senha, c_nome, c_cpf, c_email, c_senha, sessao_atual):
    ctx = dash.callback_context
    if not ctx.triggered:
        return True, "", "", None
    
    gatilho = ctx.triggered[0]["prop_id"]
    
    # 1. Se for o clique explícito de logout, limpa a sessão e abre o modal
    if "logout" in gatilho:
        return True, "Sessão encerrada com sucesso.", "text-info", None
        
    # CORREÇÃO DA TRAVA: Se clicou em qualquer outro botão reativo da barra lateral (Abas normais), não altera a sessão
    if "nav-btn" in gatilho:
        is_open_modal = True if sessao_atual is None else False
        return is_open_modal, dash.no_update, dash.no_update, sessao_atual
        
    gatilho_id = gatilho.split(".")[0]
    
    # 2. Processa a tentativa de Login
    if gatilho_id == "btn-executar-login":
        if not l_email or not l_senha:
            return True, "Por favor, informe o e-mail e a senha para acessar.", "text-danger", None
        
        if l_email in ESTADO_GLOBAL["usuarios_cadastrados"]:
            if ESTADO_GLOBAL["usuarios_cadastrados"][l_email]["senha"] == l_senha:
                user_info = ESTADO_GLOBAL["usuarios_cadastrados"][l_email]
                return False, "", "", {"nome": user_info["nome"], "role": user_info["role"]}
            else:
                return True, "Senha incorreta. Tente novamente.", "text-danger", None
        else:
            return True, "E-mail não encontrado.", "text-danger", None

    # 3. Processa a tentativa de Cadastro
    if gatilho_id == "btn-executar-cadastro":
        if not c_nome or not c_cpf or not c_email or not c_senha:
            return True, "Preencha todos os campos da aba de cadastro.", "text-danger", None
        
        if c_email in ESTADO_GLOBAL["usuarios_cadastrados"]:
            return True, "Este e-mail já está cadastrado.", "text-warning", None
        
        ESTADO_GLOBAL["usuarios_cadastrados"][c_email] = {
            "nome": c_nome,
            "senha": c_senha,
            "cpf": c_cpf,
            "role": "cliente"
        }
        return True, f"Conta criada com sucesso! Faça o login na outra aba.", "text-success", None

    return True, "", "", None

@app.callback(
    Output("aba-ativa-store", "data"),
    [Input({"type": "nav-btn", "index": ALL}, "n_clicks")],
    [State("aba-ativa-store", "data")]
)
def alternar_abas_dinamicas(n_clicks_list, aba_atual):
    ctx = dash.callback_context
    if not ctx.triggered: return aba_atual
    prop_id = ctx.triggered[0]["prop_id"]
    
    if "index" in prop_id:
        aba_clicada = re.search(r'"index":"([^"]+)"', prop_id).group(1)
        if aba_clicada == "logout":
            return aba_atual
        return aba_clicada
    return aba_atual

# === O SUPER CALLBACK UNIFICADO ===
@app.callback(
    [Output("conteudo-dinamico-abas", "children"),
     Output("botoes-sidebar-container", "children"), 
     Output("boas-vindas-principal", "children"), Output("perfil-usuario-topo", "children"),
     Output("container-principal-app", "style"),
     Output("logo-texto", "style"),
     Output("boas-vindas-principal", "style"),
     Output("perfil-usuario-topo", "style"),
     Output("sidebar-direita", "style"),
     Output("btn-alternar-tema", "children")],
    [Input("aba-ativa-store", "data"),
     Input("dados-usuario-sessao", "data"),
     Input({"type": "dinamico-input", "index": ALL}, "value"),
     Input({"type": "dinamico-select", "index": ALL}, "value"),
     Input("btn-alternar-tema", "n_clicks")]
)
def renderizar_painel_unificado_final(aba_ativa, dados_sessao, valores_dinamicos, selecoes_dinamicas, n_clicks_tema):
    if dados_sessao is None:
        tema_ativo = "claro"
        CORES = PALETAS[tema_ativo]
        conteudo_retorno = html.Div("Por favor, faça o login para acessar o sistema.", className="text-center p-5 text-muted")
        estilo_container_principal = {"backgroundColor": CORES["fundo"], "minHeight": "100vh", "padding": "20px"}
        estilo_logo_texto = {"color": CORES["verde_escuro"], "fontWeight": "bold"}
        estilo_boas_vindas = {"color": CORES["texto_principal"]}
        estilo_perfil = {"color": CORES["texto_principal"]}
        estilo_sidebar = {"backgroundColor": CORES["sidebar_bg"], "borderRadius": "15px", "minHeight": "70vh", "padding": "15px 5px"}
        
        return (
            conteudo_retorno, [], "Bem-vindo!", "👤 Visitante", estilo_container_principal, 
            estilo_logo_texto, estilo_boas_vindas, estilo_perfil, estilo_sidebar, "☀️ Modo Claro"
        )

    ctx = dash.callback_context
    if ctx.triggered:
        prop_id = ctx.triggered[0]["prop_id"]
        val_gatilho = ctx.triggered[0]["value"]
        
        if "btn-alternar-tema" in prop_id:
            ESTADO_GLOBAL["tema"] = "escuro" if ESTADO_GLOBAL["tema"] == "claro" else "claro"
        
        if val_gatilho is not None and val_gatilho != "":
            try:
                if "dinamico-input" in prop_id:
                    v_num = float(val_gatilho)
                    if "reserva-atual" in prop_id: ESTADO_GLOBAL["reserva_atual"] = v_num
                    elif "reserva-meta" in prop_id and v_num > 0: ESTADO_GLOBAL["reserva_meta"] = v_num
                    elif "valor-simulacao" in prop_id: ESTADO_GLOBAL["valor_simulado"] = v_num
                    elif "taxa-simulacao" in prop_id: ESTADO_GLOBAL["taxa_simulada"] = v_num
                    elif "tempo-simulacao" in prop_id: ESTADO_GLOBAL["tempo_simulado"] = int(v_num)
                elif "dinamico-select" in prop_id:
                    if "tipo-calculo" in prop_id: ESTADO_GLOBAL["tipo_calculo"] = val_gatilho
            except ValueError:
                pass

    tema_ativo = ESTADO_GLOBAL["tema"]
    CORES = PALETAS[tema_ativo]

    role_usuario = dados_sessao.get("role", "cliente")
    nome_completo = dados_sessao.get("nome", "Investidor")
    saudacao = f"Bem-vindo, {nome_completo.split()[0]}!"
    perfil = f"👤 {nome_completo} ({role_usuario.upper()})"

    estilo_ativo = {"fontSize": "12px", "whiteSpace": "pre-line", "borderRadius": "10px", "padding": "10px 5px", "fontWeight": "bold", "border": "none", "backgroundColor": CORES["card_bg"], "color": CORES["verde_escuro"], "boxShadow": "0px 3px 8px rgba(0,0,0,0.1)"}
    estilo_inativo = {"fontSize": "12px", "whiteSpace": "pre-line", "borderRadius": "10px", "padding": "10px 5px", "fontWeight": "bold", "border": "none", "backgroundColor": "transparent", "color": CORES["texto_mutado"]}
    class_btn = "w-100 mb-3 btn"

    botoes_sidebar = [
        html.Button("📊\nDash", id={"type": "nav-btn", "index": "dash"}, style=estilo_ativo if aba_ativa == "dash" else estilo_inativo, className=class_btn),
        html.Button("🎯\nMetas", id={"type": "nav-btn", "index": "metas"}, style=estilo_ativo if aba_ativa == "metas" else estilo_inativo, className=class_btn),
        html.Button("🥇\nConquistas", id={"type": "nav-btn", "index": "conquistas"}, style=estilo_ativo if aba_ativa == "conquistas" else estilo_inativo, className=class_btn),
        html.Button("➗\nSimular", id={"type": "nav-btn", "index": "simular"}, style=estilo_ativo if aba_ativa == "simular" else estilo_inativo, className=class_btn),
    ]

    if role_usuario == "admin":
        botoes_sidebar.append(
            html.Button("🔑\nAdmin", id={"type": "nav-btn", "index": "admin_panel"}, style=estilo_ativo if aba_ativa == "admin_panel" else estilo_inativo, className="w-100 mb-3 btn btn-danger text-white" if aba_ativa == "admin_panel" else class_btn)
        )

    botoes_sidebar.append(
        html.Button("🚪\nSair", id={"type": "nav-btn", "index": "logout"}, style=estilo_inativo, className="w-100 btn btn-outline-secondary mt-4")
    )

    res_at = ESTADO_GLOBAL["reserva_atual"]
    res_me = ESTADO_GLOBAL["reserva_meta"]
    val_sim = ESTADO_GLOBAL["valor_simulado"]
    tax_sim = ESTADO_GLOBAL["taxa_simulada"]
    tem_sim = ESTADO_GLOBAL["tempo_simulado"]
    tip_calc = ESTADO_GLOBAL["tipo_calculo"]

    ESTILO_CARD = {"borderRadius": "15px", "border": CORES["borda_card"], "boxShadow": CORES["card_box_shadow"], "backgroundColor": CORES["card_bg"], "transition": "background-color 0.3s ease"}

    # TELA 1: DASHBOARD
    carteira = puxar_carteira_b3_mock()
    total_acoes = sum(item["quantidade"] * item["cotacao"] for item in carteira["acoes"])
    total_fiis = sum(item["quantidade"] * item["cotacao"] for item in carteira["fiis"])
    patrimonio_total = total_acoes + total_fiis
    patrimonio_formatado = formatar_brl(patrimonio_total)

    layout_acoes = []
    for acao in carteira["acoes"]:
        subtotal = acao["quantidade"] * acao["cotacao"]
        layout_acoes.append(html.Div([
            html.Div([html.Strong(acao["ticker"], style={"color": CORES["verde_escuro"]}), html.Span(f" - {acao['nome']}", style={"color": CORES["texto_mutado"]}, className="small"), html.Span(formatar_brl(subtotal), className="float-end", style={"fontWeight": "bold", "color": CORES["texto_principal"]})]),
            html.Small(f"{acao['quantidade']} cotas × R$ {acao['cotacao']:.2f}".replace(".", ","), style={"color": CORES["texto_mutado"]}), html.Hr(className="my-2", style={"opacity": "0.1", "color": CORES["texto_mutado"]})
        ]))
    layout_fiis = []
    for fii in carteira["fiis"]:
        subtotal = fii["quantidade"] * fii["cotacao"]
        layout_fiis.append(html.Div([
            html.Div([html.Strong(fii["ticker"], style={"color": "#3498DB"}), html.Span(f" - {fii['nome']}", style={"color": CORES["texto_mutado"]}, className="small"), html.Span(formatar_brl(subtotal), className="float-end", style={"fontWeight": "bold", "color": CORES["texto_principal"]})]),
            html.Small(f"{fii['quantidade']} cotas × R$ {fii['cotacao']:.2f}".replace(".", ","), style={"color": CORES["texto_mutado"]}), html.Hr(className="my-2", style={"opacity": "0.1", "color": CORES["texto_mutado"]})
        ]))

    fig_patrimonio = go.Figure()
    fig_patrimonio.add_trace(go.Scatter(x=meses_historico, y=valores_historico, mode='lines+markers', line=dict(color=CORES["verde_escuro"], width=3), marker=dict(size=6, color=CORES["verde_escuro"])))
    fig_patrimonio.update_layout(xaxis=dict(showgrid=False, showline=False, showticklabels=False, zeroline=False), yaxis=dict(showgrid=False, showline=False, showticklabels=False, zeroline=False), margin=dict(l=5, r=5, t=5, b=5), paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', showlegend=False)

    layout_dash_completo = [
        dbc.Row([
            dbc.Col(dbc.Card(dbc.CardBody([html.P("📈 Patrimônio Consolidado (B3)", style={"color": CORES["texto_mutado"], "fontSize": "13px"}, className="mb-1"), html.H3(patrimonio_formatado, style={"fontWeight": "bold", "color": CORES["verde_escuro"]}), dcc.Graph(figure=fig_patrimonio, config={"displayModeBar": False}, style={"height": "90px"})]), style={**ESTILO_CARD, "height": "170px"}), width=4),
            dbc.Col(dbc.Card(dbc.CardBody([html.H6("Conceitos Básicos de Mercado", style={"fontWeight": "bold", "color": CORES["verde_escuro"], "marginBottom": "15px"}), dbc.Row([dbc.Col([html.Div(f"SELIC: {taxa_selic}", className="p-2 mb-1", style={"backgroundColor": CORES["fundo"], "borderRadius": "8px", "fontWeight": "bold", "color": CORES["verde_escuro"]}), html.Small("Taxa Básica", style={"color": CORES["texto_mutado"], "fontSize": "10px"})], width=4), dbc.Col([html.Div(f"IPCA: {taxa_ipca}", className="p-2 mb-1", style={"backgroundColor": CORES["fundo"], "borderRadius": "8px", "fontWeight": "bold", "color": CORES["verde_escuro"]}), html.Small("Inflação Oficial", style={"color": CORES["texto_mutado"], "fontSize": "10px"})], width=4), dbc.Col([html.Div(f"CDI: {taxa_cdi}", className="p-2 mb-1", style={"backgroundColor": CORES["fundo"], "borderRadius": "8px", "fontWeight": "bold", "color": CORES["verde_escuro"]}), html.Small("Certificado", style={"color": CORES["texto_mutado"], "fontSize": "10px"})], width=4)], className="text-center")]), style={**ESTILO_CARD, "height": "170px"}), width=8)
        ], className="mb-4"),
        dbc.Row([
            dbc.Col(dbc.Card(dbc.CardBody([html.Div([html.H5("📊 Seus Ativos Integrados via API B3", style={"color": CORES["verde_escuro"], "fontWeight": "bold", "display": "inline-block"}), html.Span("Ambiente de Homologação Sandbox Ativo", className="badge bg-secondary float-end", style={"fontSize": "11px"})], className="mb-3"), dbc.Row([dbc.Col([html.H6("📈 Ações", style={"fontWeight": "bold", "color": CORES["texto_principal"]}), html.Div(layout_acoes)], width=6, style={"borderRight": f"1px solid {CORES['fundo']}"}), dbc.Col([html.H6("🏢 Fundos Imobiliários (FIIs)", style={"fontWeight": "bold", "color": CORES["texto_principal"]}, className="ps-3"), html.Div(layout_fiis)], width=6)])]), style=ESTILO_CARD), width=12)
        ])
    ]

    # TELA 2: METAS
    p_reserva = (res_at / res_me) * 100 if res_me > 0 else 0
    p_barra = min(100, p_reserva)
    txt_porcentagem = f"{p_reserva:.0f}% ({formatar_brl(res_at)})"
    txt_meta_final = f"Meta final: {formatar_brl(res_me)}"

    layout_metas = [
        dbc.Card(dbc.CardBody([
            html.H4("🎯 Gestão Estatística de Metas", style={"fontWeight": "bold", "color": CORES["verde_escuro"], "marginBottom": "20px"}),
            html.P("Abaixo, configure o planejamento da sua reserva de segurança. Ajustes mudam as medalhas automaticamente.", style={"color": CORES["texto_mutado"]}, className="small mb-4"),
            dbc.Row([
                dbc.Col([
                    html.Label("Valor Atual Guardado (R$):", style={"fontWeight": "500", "color": CORES["texto_principal"]}),
                    dcc.Input(id={"type": "dinamico-input", "index": "reserva-atual"}, type="number", value=res_at, className="form-control mb-3", style={"borderRadius": "8px", "height": "42px", "backgroundColor": CORES["input_bg"], "color": CORES["texto_principal"], "border": f"1px solid {CORES['texto_mutado']}"}),
                    html.Label("Meta Final Objetivada (R$):", style={"fontWeight": "500", "color": CORES["texto_principal"]}),
                    dcc.Input(id={"type": "dinamico-input", "index": "reserva-meta"}, type="number", value=res_me, className="form-control", style={"borderRadius": "8px", "height": "42px", "backgroundColor": CORES["input_bg"], "color": CORES["texto_principal"], "border": f"1px solid {CORES['texto_mutado']}"}),
                ], width=5),
                dbc.Col([
                    html.Div([html.Span("Progresso Geral Realizado", style={"fontWeight": "bold", "color": CORES["verde_escuro"]}), html.H3(txt_porcentagem, className="mt-2", style={"fontWeight": "bold", "color": CORES["verde_escuro"]})]),
                    dbc.Progress(value=p_barra, color="success", className="mt-3 mb-2", style={"height": "25px", "borderRadius": "8px"}),
                    html.H6(txt_meta_final, style={"color": CORES["texto_mutado"]}, className="mt-3")
                ], width=7, className="ps-5 d-flex flex-column justify-content-center")
            ])
        ]), style={**ESTILO_CARD, "padding": "25px"})
    ]

    # TELA 3: CONQUISTAS
    m, s = renderizar_medalhas_html(res_at, res_me, val_sim)
    layout_conquistas = [
        dbc.Card(dbc.CardBody([
            html.H4("🏆 Seus Troféus de Evolução", style={"fontWeight": "bold", "color": CORES["verde_escuro"], "marginBottom": "20px"}),
            html.P("Navegue pelas abas do EcoFinance para desbloquear todas as insígnias dinâmicas.", style={"color": CORES["texto_mutado"]}, className="small mb-4"),
            html.Div(style={"maxHeight": "400px", "overflowY": "auto", "paddingRight": "10px"}, children=[
                dbc.Row([dbc.Col(html.Div(m[1], style=s[1], className="text-center p-3 mb-3"), width=4), dbc.Col(html.Div(m[2], style=s[2], className="text-center p-3 mb-3"), width=4), dbc.Col(html.Div(m[3], style=s[3], className="text-center p-3 mb-3"), width=4)]),
                dbc.Row([dbc.Col(html.Div(m[4], style=s[4], className="text-center p-3 mb-3"), width=4), dbc.Col(html.Div(m[5], style=s[5], className="text-center p-3 mb-3"), width=4), dbc.Col(html.Div(m[6], style=s[6], className="text-center p-3 mb-3"), width=4)]),
                dbc.Row([dbc.Col(html.Div(m[7], style=s[7], className="text-center p-3 mb-3"), width=4), dbc.Col(html.Div(m[8], style=s[8], className="text-center p-3 mb-3"), width=4), dbc.Col(html.Div(m[9], style=s[9], className="text-center p-3 mb-3"), width=4)]),
                dbc.Row([dbc.Col(html.Div(m[10], style=s[10], className="text-center p-3 mb-3"), width=4), dbc.Col(html.Div(m[11], style=s[11], className="text-center p-3 mb-3"), width=4), dbc.Col(html.Div(m[12], style=s[12], className="text-center p-3 mb-3"), width=4)]),
                dbc.Row([dbc.Col(html.Div(m[13], style=s[13], className="text-center p-3"), width=4), dbc.Col(html.Div(m[14], style=s[14], className="text-center p-3"), width=4), dbc.Col(html.Div(m[15], style=s[15], className="text-center p-3"), width=4)])
            ])
        ]), style=ESTILO_CARD)
    ]

    # TELA 4: SIMULADOR AVANÇADO
    t_fl = float(tax_sim) / 100
    if tip_calc == "milhao":
        titulo_calculadora = "🎯 Simulador: Rumo ao Primeiro Milhão"
        futuro_10 = val_sim * ((1 + t_fl) ** 10)
        futuro_20 = val_sim * ((1 + t_fl) ** 20)
        Falta_milhao = max(0, 1000000 - val_sim)
        texto_resultado_1 = f"Patrimônio em 10 anos: {formatar_brl(futuro_10)}"
        texto_resultado_2 = f"Patrimônio em 20 anos: {formatar_brl(futuro_20)}"
        texto_resultado_3 = f"Para o Milhão, faltam aportes de: {formatar_brl(Falta_milhao)}"
        valor_grafico_evoluido = futuro_10
    elif tip_calc == "bola_neve":
        titulo_calculadora = "❄️ Simulador: Viver de Renda (Bola de Neve)"
        taxa_mensal = t_fl / 12
        capital_necessario = (val_sim / taxa_mensal) if taxa_mensal > 0 else 0
        rendimento_estimado_ano = patrimonio_total * t_fl
        texto_resultado_1 = f"Sua Meta de Renda Mensal: {formatar_brl(val_sim)}"
        texto_resultado_2 = f"Capital necessário investido: {formatar_brl(capital_necessario)}"
        texto_resultado_3 = f"Sua carteira B3 atual gera aprox: {formatar_brl(rendimento_estimado_ano/12)}/mês"
        valor_grafico_evoluido = capital_necessario if capital_necessario < 1000000 else 500000
    else: 
        titulo_calculadora = "⚖️ Simulador: Juros Compostos Customizados"
        total_acumulado = val_sim * ((1 + t_fl) ** tem_sim)
        ganho_juros = max(0, total_acumulado - val_sim)
        texto_resultado_1 = f"Montante Final em {tem_sim} anos: {formatar_brl(total_acumulado)}"
        texto_resultado_2 = f"Total bruto aportado: {formatar_brl(val_sim)}"
        texto_resultado_3 = f"Total acumulado apenas em juros: {formatar_brl(ganho_juros)}"
        valor_grafico_evoluido = ganho_juros

    fig_rosca = go.Figure(data=[go.Pie(labels=['Investido', 'Evolução/Alvo'], values=[val_sim, valor_grafico_evoluido], hole=0.7, marker_colors=[CORES["sidebar_bg"], CORES["verde_escuro"]], textinfo='none')])
    fig_rosca.update_layout(margin=dict(l=0, r=0, t=0, b=0), showlegend=False, paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')

    layout_simular = [
        dbc.Card(dbc.CardBody([
            html.H4(titulo_calculadora, style={"fontWeight": "bold", "color": CORES["verde_escuro"], "marginBottom": "15px"}),
            html.P("Escolha o modelo matemático de simulação igual às ferramentas do Investidor 10.", style={"color": CORES["texto_mutado"]}, className="small mb-4"),
            dbc.Row([
                dbc.Col([
                    html.Label("Selecione o Tipo de Cálculo:", style={"fontWeight": "600", "color": CORES["verde_escuro"]}),
                    dcc.Dropdown(id={"type": "dinamico-select", "index": "tipo-calculo"}, options=[{"label": "📊 Juros Compostos Puro", "value": "oportunidade"}, {"label": "🎯 Rumo ao Primeiro Milhão", "value": "milhao"}, {"label": "❄️ Meta Viver de Renda (Bola de Neve)", "value": "bola_neve"}], value=tip_calc, clearable=False, className="mb-4", style={"backgroundColor": CORES["input_bg"], "color": "#111111"})
                ], width=12)
            ]),
            dbc.Row([
                dbc.Col([
                    html.Label("Valor de Aporte / Alvo (R$):", style={"fontWeight": "500", "color": CORES["texto_principal"]}),
                    dcc.Input(id={"type": "dinamico-input", "index": "valor-simulacao"}, type="number", value=val_sim, className="form-control mb-3", style={"borderRadius": "8px", "height": "42px", "backgroundColor": CORES["input_bg"], "color": CORES["texto_principal"], "border": f"1px solid {CORES['texto_mutado']}"}),
                    html.Label("Taxa de Juros Anual Desejada (%):", style={"fontWeight": "500", "color": CORES["texto_principal"]}),
                    dcc.Input(id={"type": "dinamico-input", "index": "taxa-simulacao"}, type="number", value=tax_sim, className="form-control mb-3", style={"borderRadius": "8px", "height": "42px", "backgroundColor": CORES["input_bg"], "color": CORES["texto_principal"], "border": f"1px solid {CORES['texto_mutado']}"}),
                    html.Label("Tempo de Investimento (Anos):", style={"fontWeight": "500", "color": CORES["texto_principal"]}),
                    dcc.Input(id={"type": "dinamico-input", "index": "tempo-simulacao"}, type="number", value=tem_sim, className="form-control mb-4", style={"borderRadius": "8px", "height": "42px", "backgroundColor": CORES["input_bg"], "color": CORES["texto_principal"], "border": f"1px solid {CORES['texto_mutado']}"}),
                    html.Div(texto_resultado_1, className="p-3 mb-2", style={"fontWeight": "bold", "backgroundColor": CORES["fundo"], "color": CORES["texto_principal"], "borderRadius": "8px", "fontSize": "14px"}),
                    html.Div(texto_resultado_2, className="p-3 mb-2", style={"fontWeight": "bold", "backgroundColor": CORES["fundo"], "color": CORES["texto_principal"], "borderRadius": "8px", "fontSize": "14px"}),
                    html.Div(texto_resultado_3, className="p-3 mb-2", style={"fontWeight": "bold", "backgroundColor": CORES["fundo"], "color": CORES["texto_principal"], "borderRadius": "8px", "fontSize": "14px"}),
                ], width=6),
                dbc.Col([dcc.Graph(figure=fig_rosca, config={"displayModeBar": False}, style={"height": "320px"})], width=6)
            ])
        ]), style=ESTILO_CARD)
    ]

    # PAINEL MASTER DE ADMINISTRAÇÃO
    linhas_usuarios = []
    for email, dados in ESTADO_GLOBAL["usuarios_cadastrados"].items():
        linhas_usuarios.append(html.Tr([
            html.Td(dados["nome"], style={"color": CORES["texto_principal"]}),
            html.Td(email, style={"color": CORES["texto_principal"]}),
            html.Td(dados["cpf"], style={"color": CORES["texto_principal"]}),
            html.Td(html.Span(dados["role"].upper(), className="badge bg-danger" if dados["role"] == "admin" else "badge bg-info"))
        ]))

    layout_admin_panel = [
        dbc.Card(dbc.CardBody([
            html.H4("🔑 Painel de Controle do Administrador (Master)", style={"fontWeight": "bold", "color": "#A83232", "marginBottom": "15px"}),
            html.P("Esta tela é estritamente sigilosa. Apenas contas com a role 'admin' possuem autorização para visualização.", className="text-muted small mb-4"),
            html.H5("Usuários Cadastrados na Sessão Global", style={"fontWeight": "bold", "color": CORES["texto_principal"], "marginBottom": "15px"}),
            dbc.Table([
                html.Thead(html.Tr([html.Th("Nome"), html.Th("E-mail"), html.Th("CPF"), html.Th("Nível de Permissão")])),
                html.Tbody(linhas_usuarios)
            ], bordered=True, hover=True, responsive=True, style={"borderColor": CORES["texto_mutado"]})
        ]), style=ESTILO_CARD)
    ]

    if aba_ativa == "admin_panel" and role_usuario == "admin":
        conteudo_retorno = layout_admin_panel
    elif aba_ativa == "metas":
        conteudo_retorno = layout_metas
    elif aba_ativa == "conquistas":
        conteudo_retorno = layout_conquistas
    elif aba_ativa == "simular":
        conteudo_retorno = layout_simular
    else:
        conteudo_retorno = layout_dash_completo

    estilo_container_principal = {"backgroundColor": CORES["fundo"], "minHeight": "100vh", "padding": "20px", "transition": "background-color 0.3s ease"}
    estilo_logo_texto = {"color": CORES["verde_escuro"], "fontWeight": "bold", "transition": "color 0.3s ease"}
    estilo_boas_vindas = {"color": CORES["texto_principal"], "transition": "color 0.3s ease"}
    estilo_perfil = {"color": CORES["texto_principal"]}
    estilo_sidebar = {"backgroundColor": CORES["sidebar_bg"], "borderRadius": "15px", "minHeight": "70vh", "padding": "15px 5px", "transition": "background-color 0.3s ease"}
    
    texto_botao_tema = "☀️ Modo Claro" if tema_ativo == "claro" else "🌙 Modo Escuro"

    return (
        conteudo_retorno, botoes_sidebar, saudacao, perfil, estilo_container_principal, 
        estilo_logo_texto, estilo_boas_vindas, estilo_perfil, estilo_sidebar, texto_botao_tema
    )

if __name__ == '__main__':
    app.run(debug=True)