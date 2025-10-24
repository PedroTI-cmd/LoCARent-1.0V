# LoCarent - Sistema de Locadora de Carros (v0.5 - PEDRO BARROSO SILVA - 21/10 - CONCLUIDO)
import sqlite3
import csv
import os
import time
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Prompt
from rich import box
from rich.text import Text
from rich.align import Align
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
from rich.layout import Layout
import re 
from datetime import datetime
import random
from contextlib import contextmanager

PRECOS_CLASSE = {
    'A': 100, 
    'B': 200,
    'C': 300,
    'D': 400,
    'E': 500
}

NFE_TAXA_SERVICO = 50.00
NFE_DESCONTO = 30.00
NFE_ALIQUOTA_ISS = 0.05

DB_FILE = 'locarent.db'
tema_atual = "dark"
console = Console()
inicio_sessao = time.time()


@contextmanager
def get_db_connection():
    """
    Fornece uma conexão com o banco de dados como um gerenciador de contexto.
    Garante que a conexão seja fechada automaticamente.
    """
    conn = None
    try:
        conn = sqlite3.connect(DB_FILE)
        yield conn
    except sqlite3.Error as e:
        console.print(f"[bold red]Erro de banco de dados: {e}[/bold red]")
    finally:
        if conn:
            conn.close()

def definir_tema():
    global tema_atual, console
    os.system('cls' if os.name == 'nt' else 'clear')
    escolha = Prompt.ask(
        "[bold cyan]Escolha o tema:[/bold cyan]\n[bold yellow]1[/bold yellow] - Escuro\n[bold yellow]2[/bold yellow] - Claro",
        choices=["1", "2"], default="1"
    )
    tema_atual = "dark" if escolha == "1" else "light"
    console.clear()
    return tema_atual


def cor(claro, escuro):
    """
    Retorna uma cor com base no tema atual.

    Args:
        claro (str): A cor para o tema 'light'.
        escuro (str): A cor para o tema 'dark'.

    Returns:
        str: A string de cor apropriada para o tema.
    """
    return claro if tema_atual == "light" else escuro


def tela_inicial():
    """Exibe a tela de boas-vindas e a barra de progresso de inicialização."""
    console.clear()
    logo = Text("""
                               __         ______     ______     ______     ______     ______     __   __     ______  
                              ╱╲ ╲       ╱╲  __ ╲   ╱╲  ___╲   ╱╲  __ ╲   ╱╲  == ╲   ╱╲  ___╲   ╱╲ "─.╲ ╲   ╱╲__  _╲ 
                              ╲ ╲ ╲____  ╲ ╲ ╲╱╲ ╲  ╲ ╲ ╲____  ╲ ╲  __ ╲  ╲ ╲  __<   ╲ ╲  __╲   ╲ ╲ ╲─.  ╲  ╲╱_╱╲ ╲╱ 
                               ╲ ╲_____╲  ╲ ╲_____╲  ╲ ╲_____╲  ╲ ╲_╲ ╲_╲  ╲ ╲_╲ ╲_╲  ╲ ╲_____╲  ╲ ╲_╲╲"╲_╲    ╲ ╲_╲ 
                                ╲╱_____╱   ╲╱_____╱   ╲╱_____╱   ╲╱_╱╲╱_╱   ╲╱_╱ ╱_╱   ╲╱_____╱   ╲╱_╱ ╲╱_╱     ╲╱_╱ 
                                                                                                                                
""", style=cor("bold black", "bold blue"), justify="center")

    console.print(logo)
    console.print(Align.center(Text("🚗 Sistema de Gerenciamento de Locadora de Carros", style=cor("bold black", "bold white"))))
    console.print("\n")

    with Progress(
        SpinnerColumn(spinner_name="dots"),
        BarColumn(bar_width=None, complete_style=cor("cyan", "bright_cyan")),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TextColumn(cor("[bold cyan]{task.description}", "[bold bright_white]{task.description}")),
        console=console,
        transient=True,
    ) as progress:
        tarefa = progress.add_task("Inicializando LoCarent...", total=100)
        for i in range(100):
            progress.update(tarefa, advance=1)
            time.sleep(0.03)
    console.clear()
    console.print(Panel.fit("✅ [bold green]Sistema iniciado com sucesso![/bold green]", border_style="green"))
    time.sleep(1)
    console.clear()


def inicializar_banco():
    """Cria as tabelas do banco de dados se elas não existirem."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS carros (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            modelo TEXT NOT NULL,
            marca TEXT NOT NULL,
            ano INTEGER NOT NULL,
            placa TEXT NOT NULL UNIQUE,
            classe TEXT NOT NULL,
            disponivel TEXT NOT NULL,
            valor_compra REAL,
            data_cadastro TEXT NOT NULL
        )
    ''')
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS alugueis (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            carro_id INTEGER NOT NULL,
            nome_cliente TEXT NOT NULL,
            data_aluguel TEXT NOT NULL,
            data_devolucao TEXT,
            status TEXT NOT NULL,
            dias_alugado INTEGER,
            valor_total REAL,
            km_rodados INTEGER,
            FOREIGN KEY (carro_id) REFERENCES carros(id)
        )
    ''')
        conn.commit()


def banner_titulo():
    """Exibe o banner do título do sistema."""
    titulo = Text("🚘 LoCarent - Sistema de Locadora de Carros 🚘", style=cor("bold blue", "bold cyan"), justify="center")
    console.rule(titulo, style=cor("blue", "bright_blue"))


def obter_estatisticas():
    """
    Busca dados do banco e calcula estatísticas da frota.

    Returns:
        Panel: Um painel Rich com as estatísticas formatadas.
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT ano, disponivel FROM carros")
        dados = cursor.fetchall()
    if not dados:
        return Panel.fit("📊 Nenhum carro cadastrado ainda.", border_style="yellow")

    total = len(dados)
    disponiveis = sum(1 for d in dados if d[1].lower() == "sim")
    alugados = total - disponiveis
    media_ano = sum(d[0] for d in dados) / total

    conteudo = (
        f"[bold cyan]📊 Estatísticas da Frota[/bold cyan]\n\n"
        f"🚗 Total de carros: [bold]{total}[/bold]\n"
        f"✅ Disponíveis: [bold green]{disponiveis}[/bold green]\n"
        f"🔴 Alugados: [bold red]{alugados}[/bold red]\n"
        f"📆 Média de ano dos veículos: [bold]{media_ano:.1f}[/bold]"
    )
    return Panel.fit(conteudo, border_style="bright_cyan")


def menu():
    """
    Exibe o menu principal e solicita a escolha do usuário.

    Returns:
        str: A opção escolhida pelo usuário.
    """
    os.system('cls' if os.name == 'nt' else 'clear')
    layout = Layout()
    layout.split_column(
        Layout(name="principal", ratio=10),
    )
    banner_titulo()
    menu_texto = (
        "[bold yellow]1[/bold yellow] • Cadastrar Carro\n"
        "[bold yellow]2[/bold yellow] • Listar Carros\n"
        "[bold yellow]3[/bold yellow] • Excluir Carro\n"
        "[bold yellow]4[/bold yellow] • Exportar CSV\n"
        "[bold yellow]5[/bold yellow] • Estatísticas\n"
        "[bold green]6[/bold green] • Alugar carro\n"
        "[bold red]7[/bold red] • Devolver carro\n"
        "[bold yellow]8[/bold yellow] • Histórico de Aluguéis\n"
        "[bold yellow]9[/bold yellow] • Alterar Disponibilidade\n"
        "[bold blue]10[/bold blue] • Simular NF-e (Teste)\n"

        "[bold red]11[/bold red] • Sair"
    )
    painel_menu = Panel.fit(
        Align.center(menu_texto),
        title="[bold blue]Menu Principal[/bold blue]",
        border_style=cor("cyan", "bright_cyan"),
        padding=(1, 6),
        box=box.ROUNDED
    )
    layout["principal"].update(painel_menu)
    console.print(layout)
    return Prompt.ask("[bold cyan]Selecione uma opção[/bold cyan]")


def cadastrar_carro(modelo, marca, ano, placa, classe, disponivel, valor_compra):
    """
    Cadastra um novo carro no banco de dados.

    Args:
        modelo (str): Modelo do carro.
        marca (str): Marca do carro.
        ano (str): Ano de fabricação do carro.
        placa (str): Placa do carro.
        classe (str): Classe do carro (A, B, C, D, E).
        disponivel (str): "Sim" ou "Não".
        valor_compra (str): Valor de compra/mercado do carro.
    """
    try:
        ano_int = int(ano)
        if not (1900 <= ano_int <= datetime.now().year + 1):
            console.print("[bold red]❌ Ano inválido.[/bold red]")
            return
        
        data_atual = datetime.now().strftime('%d/%m/%Y %H:%M:%S')
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO carros (modelo, marca, ano, placa, classe, disponivel, valor_compra, data_cadastro)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (modelo.strip(), marca.strip(), ano_int, placa.strip().upper(), classe.upper(), disponivel.strip().capitalize(), float(valor_compra), data_atual))
            conn.commit()
            console.print(Panel.fit(f"✅ [bold green]{modelo} ({placa})[/bold green] cadastrado com sucesso!", border_style="green"))
    except sqlite3.IntegrityError:
        console.print(f"[bold red]Erro ao cadastrar:[/bold red] A placa '{placa.strip().upper()}' já existe no sistema.")
    except Exception as e:
        console.print(f"[bold red]Erro ao cadastrar:[/bold red] {e}")


def listar_carros():
    """Exibe uma tabela com todos os carros cadastrados."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM carros ORDER BY modelo")
        carros = cursor.fetchall()
    console.rule("[bold cyan]🚗 CARROS CADASTRADOS[/bold cyan]")
    if not carros:
        console.print(Panel.fit("⚠️ Nenhum carro cadastrado.", border_style="yellow"))
        return
    table = Table(
        title="[bold bright_white]Frota Cadastrada[/bold bright_white]",
        box=box.MINIMAL_DOUBLE_HEAD,
        border_style=cor("cyan", "bright_cyan"),
        header_style="bold bright_cyan",
        show_lines=True
    )
    table.add_column("ID", justify="center", style="bright_yellow")
    table.add_column("Modelo", style="bold white")
    table.add_column("Marca", style="cyan")
    table.add_column("Ano", justify="center", style="white")
    table.add_column("Placa", justify="center", style="bright_white")
    table.add_column("Classe", justify="center", style="magenta")
    table.add_column("Disponível", justify="center", style="green")
    table.add_column("Valor (R$)", justify="right", style="yellow")
    table.add_column("Data Cadastro", style="dim")
    for id, modelo, marca, ano, placa, classe, disponivel, valor_compra, data in carros:
        disp_cor = "[green]Sim[/green]" if disponivel.lower() == "sim" else "[red]Não[/red]"
        table.add_row(str(id), modelo, marca, str(ano), placa, classe, disp_cor, f"{valor_compra:,.2f}", data)
    console.print(table)
    console.print(f"[bold cyan]Total de carros:[/bold cyan] {len(carros)}", justify="right")


def excluir_carro():
    """Solicita um ID e exclui o carro correspondente do banco de dados."""
    listar_carros()
    try:
        id_excluir = Prompt.ask("\n[bold yellow]Digite o ID para excluir (ou deixe vazio para cancelar)[/bold yellow]")
        if not id_excluir.strip():
            console.print("[cyan]Operação cancelada.[/cyan]")
            return
        id_int = int(id_excluir)
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT modelo, placa FROM carros WHERE id = ?", (id_int,))
            registro = cursor.fetchone()
            if not registro:
                console.print(Panel.fit(f"⚠️ Nenhum carro com ID [bold yellow]{id_int}[/bold yellow].", border_style="yellow"))
            else:
                nome_alvo = f"{registro[0]} ({registro[1]})"
                confirm = Prompt.ask(f"Excluir [bold cyan]{nome_alvo}[/bold cyan]? (s/n)", choices=["s", "n"], default="n")
                if confirm.lower() == 's':
                    cursor.execute("DELETE FROM carros WHERE id = ?", (id_int,))
                    conn.commit()
                    console.print(Panel.fit(f"🗑️ [bold cyan]{nome_alvo}[/bold cyan] removido!", border_style="green"))
                else:
                    console.print("[cyan]Exclusão cancelada.[/cyan]")
    except ValueError:
        console.print("[bold red]❌ ID inválido.[/bold red]")


def editar_disponibilidade():
    """Alterna o status de disponibilidade de um carro (Sim/Não)."""
    listar_carros()
    try:
        id_carro = Prompt.ask("\n[bold yellow]Digite o ID do carro para alterar disponibilidade (ou vazio para cancelar)[/bold yellow]")
        if not id_carro.strip():
            console.print("[cyan]Operação cancelada.[/cyan]")
            return

        id_int = int(id_carro)
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT modelo, placa, classe, disponivel FROM carros WHERE id = ?", (id_int,))
            registro = cursor.fetchone()

            if not registro:
                console.print(Panel.fit(f"⚠️ Nenhum carro com o ID [bold yellow]{id_int}[/bold yellow].", border_style="yellow"))
                return

            modelo, placa, classe, disponivel = registro
            novo_status = "Não" if disponivel == "Sim" else "Sim"

            confirm = Prompt.ask(
                f"O carro [bold cyan]{modelo} ({placa})[/bold cyan] (Classe {classe}) está atualmente [bold green]{disponivel}[/bold green]. "
                f"Deseja alterar para [bold yellow]{novo_status}[/bold yellow]?",
                choices=["s", "n"], default="s"
            )

            if confirm.lower() == 's':
                cursor.execute("UPDATE carros SET disponivel = ? WHERE id = ?", (novo_status, id_int))
                conn.commit()
                console.print(
                    Panel.fit(
                        f"🚗 Disponibilidade do carro [bold cyan]{modelo} ({placa})[/bold cyan] atualizada para [bold green]{novo_status}[/bold green]!",
                        border_style="green"
                    )
                )
            else:
                console.print("[cyan]Alteração cancelada.[/cyan]")

    except ValueError:
        console.print("[bold red]❌ O ID deve ser um número inteiro.[/bold red]")


def _display_carros_disponiveis(carros_disponiveis):
    """Exibe uma tabela de carros disponíveis para aluguel"""
    console.rule("[bold green]🚗 ALUGAR CARRO - VEÍCULOS DISPONÍVEIS[/bold green]")
    if not carros_disponiveis:
        console.print(Panel.fit("😔 Nenhum carro disponível para aluguel no momento.", border_style="yellow"))
        return False

    table = Table(box=box.MINIMAL, border_style=cor("cyan", "bright_cyan"), header_style="bold bright_cyan")
    table.add_column("ID", justify="center", style="bright_yellow")
    table.add_column("Modelo", style="bold white")
    table.add_column("Marca", style="cyan")
    table.add_column("Placa", justify="center", style="bright_white")
    for id_carro, modelo, marca, _, placa, classe, *_ in carros_disponiveis:
        table.add_row(str(id_carro), f"{modelo} (Classe {classe})", marca, placa)
    console.print(table)
    return True


def alugar_carro():
    """Gerencia o processo de aluguel de um carro"""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM carros WHERE disponivel = 'Sim' ORDER BY modelo")
            carros_disponiveis = cursor.fetchall()

            if not _display_carros_disponiveis(carros_disponiveis):
                return

            id_alugar = Prompt.ask("\n[bold yellow]Digite o ID do carro para alugar (ou deixe vazio para cancelar)[/bold yellow]")
            if not id_alugar or not id_alugar.strip():
                console.print("[cyan]Operação cancelada.[/cyan]")
                return

            id_int = int(id_alugar)
            cursor.execute("SELECT modelo, placa, classe FROM carros WHERE id = ? AND disponivel = 'Sim'", (id_int,))
            carro = cursor.fetchone()

            if not carro:
                console.print(Panel.fit(f"⚠️ Carro com ID [bold yellow]{id_int}[/bold yellow] não encontrado ou não está disponível.", border_style="yellow"))
            else:
                nome_cliente = Prompt.ask("[bold cyan]Nome do cliente[/bold cyan]")
                if not nome_cliente.strip():
                    console.print("[bold red]❌ Nome do cliente não pode ser vazio. Operação cancelada.[/bold red]")
                    return

                modelo_carro, placa_carro, classe_carro = carro
                custo_fixo_diario = PRECOS_CLASSE.get(classe_carro, 0)

                dias_aluguel = int(Prompt.ask("[bold cyan]Por quantos dias deseja alugar?[/bold cyan]"))
                
                valor_total = custo_fixo_diario * dias_aluguel

                resumo_painel = Panel(
                    f"Cliente: [bold cyan]{nome_cliente.strip()}[/bold cyan]\n"
                    f"Carro: [bold]{modelo_carro} ({placa_carro})[/bold] - Classe [magenta]{classe_carro}[/magenta]\n"
                    f"Período: [bold]{dias_aluguel}[/bold] dias\n"
                    f"Contrato: [bold]Quilometragem Livre[/bold]\n\n"
                    f"----------------------------------\n"
                    f"Valor Total: [bold green]R$ {valor_total:,.2f}[/bold green]",
                    title="[bold]Resumo do Aluguel[/bold]",
                    border_style="green",
                    padding=(1, 2)
                )
                console.print(resumo_painel)

                confirm = Prompt.ask("Confirmar aluguel?", choices=["s", "n"], default="s")
                if confirm.lower() != 's':
                    console.print("[cyan]Operação cancelada.[/cyan]")
                    return

                data_aluguel = datetime.now().strftime('%d/%m/%Y %H:%M:%S')
                cursor.execute("UPDATE carros SET disponivel = 'Não' WHERE id = ?", (id_int, ))
                cursor.execute(
                    "INSERT INTO alugueis (carro_id, nome_cliente, data_aluguel, status, dias_alugado, valor_total) VALUES (?, ?, ?, ?, ?, ?)",
                    (id_int, nome_cliente.strip(), data_aluguel, 'ativo', dias_aluguel, valor_total)
                )
                conn.commit()
                console.print(Panel.fit(f"✅ [bold green]Carro {modelo_carro} ({placa_carro}) alugado para {nome_cliente.strip()} com sucesso![/bold green]", border_style="green"))

    except ValueError:
        console.print("[bold red]❌ ID inválido.[/bold red]")


def _display_carros_alugados(carros_alugados):
    """Exibe uma tabela de carros atualmente alugados."""
    console.rule("[bold red]🚗 DEVOLVER CARRO - VEÍCULOS ALUGADOS[/bold red]")
    if not carros_alugados:
        console.print(Panel.fit("👍 Nenhum carro alugado no momento.", border_style="green"))
        return False

    table = Table(box=box.MINIMAL, border_style="red", header_style="bold red")
    table.add_column("ID", style="bright_yellow")
    table.add_column("Modelo", style="white")
    table.add_column("Cliente", style="cyan")
    table.add_column("Data Aluguel", style="dim")
    for id_carro, modelo, _, cliente, data_aluguel in carros_alugados:
        table.add_row(str(id_carro), modelo, cliente, data_aluguel)
    console.print(table)
    return True


def devolver_carro():
    """Gerencia o processo de devolução de um carro"""
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
        SELECT c.id, c.modelo, c.placa, a.nome_cliente, a.data_aluguel
        FROM carros c JOIN alugueis a ON c.id = a.carro_id
        WHERE a.status = 'ativo' ORDER BY a.data_aluguel
    """)
            carros_alugados = cursor.fetchall()

            if not _display_carros_alugados(carros_alugados):
                return

            id_devolver = Prompt.ask("\n[bold yellow]Digite o ID do carro para devolver (ou deixe vazio para cancelar)[/bold yellow]")
            if not id_devolver.strip():
                console.print("[cyan]Operação cancelada.[/cyan]")
                return

            id_int = int(id_devolver)
            
            cursor.execute("SELECT c.modelo, c.placa, a.nome_cliente, a.valor_total, a.dias_alugado, a.data_aluguel FROM alugueis a JOIN carros c ON a.carro_id = c.id WHERE a.carro_id = ? AND a.status = 'ativo'", (id_int,))
            dados_aluguel = cursor.fetchone()

            if not dados_aluguel:
                console.print(Panel.fit(f"⚠️ Carro com ID [bold yellow]{id_int}[/bold yellow] não encontrado na lista de alugados.", border_style="yellow"))
                return

            data_devolucao = datetime.now().strftime('%d/%m/%Y %H:%M:%S')
            km_rodados = int(Prompt.ask("[bold cyan]Quantos KMs foram rodados neste aluguel?[/bold cyan]"))
            
            cursor.execute("UPDATE alugueis SET status = 'concluido', data_devolucao = ?, km_rodados = ? WHERE carro_id = ? AND status = 'ativo'",
                (data_devolucao, km_rodados, id_int)
            )
            cursor.execute("UPDATE carros SET disponivel = 'Sim' WHERE id = ?", (id_int,))
            conn.commit()

            if cursor.rowcount > 0:
                console.print(Panel.fit(f"✅ [bold green]Carro ID {id_int} devolvido com sucesso![/bold green]", border_style="green"))
                
                gerar_nfe = Prompt.ask("\n[bold cyan]Deseja gerar a NF-e simulada para esta devolução?[/bold cyan]", choices=["s", "n"], default="s")
                if gerar_nfe.lower() == 's':
                    modelo, placa, cliente, valor_base, dias_contratados, dt_aluguel = dados_aluguel
                    simular_nfe(modelo, placa, cliente, valor_base, dias_contratados, dt_aluguel, data_devolucao)
            else:
                
                console.print(Panel.fit(f"⚠️ Erro ao tentar devolver o carro com ID [bold yellow]{id_int}[/bold yellow].", border_style="yellow"))

    except ValueError:
        console.print("[bold red]❌ Entrada inválida. O ID e os KMs devem ser números.[/bold red]")


def simular_nfe(modelo_carro, placa_carro, nome_cliente, valor_locacao, dias_alugado, data_aluguel, data_devolucao):
    """
    Simula a geração e exibição de uma Nota Fiscal Eletrônica (NF-e).

    Args:
        modelo_carro (str): Modelo do carro.
        placa_carro (str): Placa do carro.
        nome_cliente (str): Nome do cliente.
        valor_locacao (float): Valor base da locação.
        dias_alugado (int): Quantidade de dias que o carro foi alugado.
        data_aluguel (str): Data e hora do início do aluguel.
        data_devolucao (str): Data e hora da devolução.
    """
    console.clear()
    banner_titulo()
    console.print(Align.center(Text("📄 Simulação de Emissão de NF-e", style="bold yellow")))
    
    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), transient=True) as progress:
        progress.add_task("Gerando XML...", total=None)
        time.sleep(1.5)
        progress.add_task("Validando dados...", total=None)
        time.sleep(1.5)
        progress.add_task("Emitindo NF-e Simulada...", total=None)
        time.sleep(2)
    
    console.print(Panel.fit("✅ [bold green]NF-e Emitida com sucesso![/bold green]", border_style="green"))
    time.sleep(1)
    console.clear()
    
    numero_nfe = random.randint(1000, 9999)
    data_emissao = datetime.now().strftime("%d/%m/%Y")
    taxa_servico = NFE_TAXA_SERVICO
    desconto = NFE_DESCONTO

    dt_inicio = datetime.strptime(data_aluguel, '%d/%m/%Y %H:%M:%S')
    dt_fim = datetime.strptime(data_devolucao, '%d/%m/%Y %H:%M:%S')
    dias_reais = (dt_fim - dt_inicio).days
    if dias_reais == 0: dias_reais = 1

    taxa_atraso = 0
    if dias_reais > dias_alugado:
        dias_excedentes = dias_reais - dias_alugado
        taxa_atraso = dias_excedentes * (valor_locacao / dias_alugado) * 1.25 

    subtotal = valor_locacao + taxa_servico + taxa_atraso
    total_nfe = subtotal - desconto
    iss_simulado = total_nfe * NFE_ALIQUOTA_ISS
    valor_final = total_nfe + iss_simulado


    layout_nfe = Layout()
    layout_nfe.split(
        Layout(name="header", size=5),
        Layout(name="itens", ratio=1),
        Layout(name="total", size=7),
        Layout(name="footer", size=3)
    )


    header_content = Text(f"""
LoCarent - Locadora de Veículos LTDA
CNPJ (fictício): 12.345.678/0001-99
""", justify="center", style="blue")
    layout_nfe["header"].update(
        Panel(header_content, title=f"[bold blue]NF-e Simulada - Nº {numero_nfe}[/bold blue]", subtitle=f"[blue]Data: {data_emissao}[/blue]", box=box.DOUBLE_EDGE, border_style="blue")
    )


    tabela_itens = Table(title="[bold yellow]Itens da Locação[/bold yellow]", box=box.ROUNDED, border_style="yellow", header_style="bold yellow")
    tabela_itens.add_column("Item", justify="center")
    tabela_itens.add_column("Descrição")
    tabela_itens.add_column("Qtde", justify="center")
    tabela_itens.add_column("Valor Unit.", justify="right")
    tabela_itens.add_column("Subtotal", justify="right")
    
    valor_diaria = 0
    if dias_alugado > 0: 
        valor_diaria = valor_locacao / dias_alugado

    tabela_itens.add_row("1", f"Locação veículo {modelo_carro} (contratado)", f"{dias_alugado}d", f"{valor_diaria:,.2f}", f"{valor_locacao:,.2f}")
    tabela_itens.add_row("2", "Taxa de serviço/seguro", "1", f"{taxa_servico:,.2f}", f"{taxa_servico:,.2f}")
    if taxa_atraso > 0:
        tabela_itens.add_row("3", f"Taxa por Dias Excedentes ({dias_excedentes}d)", "1", f"{taxa_atraso:,.2f}", f"{taxa_atraso:,.2f}", style="bold red")

    layout_nfe["itens"].update(Align.center(tabela_itens))


    resumo_texto = Text()
    resumo_texto.append(f"Subtotal: R$ {subtotal:,.2f}\n", style="white")
    resumo_texto.append(f"Descontos: R$ {desconto:,.2f}\n", style="red")
    resumo_texto.append(f"Total NF-e: R$ {total_nfe:,.2f}\n", style="bold green")
    resumo_texto.append(f"ISS Simulado ({NFE_ALIQUOTA_ISS:.0%}): R$ {iss_simulado:,.2f}\n", style="dim")
    resumo_texto.append(f"Valor Final: R$ {valor_final:,.2f}", style="bold bright_green")
    layout_nfe["total"].update(Panel(Align.right(resumo_texto), title="[bold green]Totais[/bold green]", border_style="green"))


    layout_nfe["footer"].update(Panel(Text("*Documento sem valor fiscal*", style="dim", justify="center")))

    console.print(layout_nfe)


    danfe_texto = f"""
----------------------------------------------------------
            LOCARENT - SIMULAÇÃO NF-e #{numero_nfe}
----------------------------------------------------------
Cliente: {nome_cliente}
CPF (fictício): {random.randint(100,999)}.{random.randint(100,999)}.{random.randint(100,999)}-{random.randint(10,99)}
Veículo: {modelo_carro} - {placa_carro}
Período: {dt_inicio.strftime('%d/%m/%Y')} a {dt_fim.strftime('%d/%m/%Y')} ({dias_reais} dias)
Total: R$ {valor_final:,.2f}
----------------------------------------------------------
*Documento sem valor fiscal*
"""

    salvar = Prompt.ask("\n[bold cyan]Deseja salvar esta simulação em arquivo .txt?[/bold cyan]", choices=["s", "n"], default="n")
    if salvar.lower() == 's':
        filename = f"NFe_Simulada_{numero_nfe}_{nome_cliente.replace(' ', '_')}.txt"
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write("==========================================================\n")
                f.write("            LOCARENT - SIMULAÇÃO NF-e\n")
                f.write("==========================================================\n\n")
                f.write(f"NF-e Simulada - Nº {numero_nfe}\n")
                f.write(f"Data de Emissão: {data_emissao}\n\n")
                f.write(f"Cliente: {nome_cliente}\n")
                f.write(f"Veículo: {modelo_carro} ({placa_carro})\n\n")
                f.write("--- Itens ---\n")
                f.write(f"1. Locação (contratado): {dias_alugado}d x R$ {valor_diaria:,.2f} = R$ {valor_locacao:,.2f}\n")
                f.write(f"2. Taxa de serviço: 1 x R$ {taxa_servico:,.2f} = R$ {taxa_servico:,.2f}\n\n")
                if taxa_atraso > 0:
                    f.write(f"3. Taxa por Atraso: 1 x R$ {taxa_atraso:,.2f} = R$ {taxa_atraso:,.2f}\n")
                f.write("--- Totais ---\n")
                f.write(f"Subtotal: R$ {subtotal:,.2f}\n")
                f.write(f"Descontos: R$ {desconto:,.2f}\n")
                f.write(f"Total NF-e: R$ {total_nfe:,.2f}\n")
                f.write(f"ISS Simulado ({NFE_ALIQUOTA_ISS:.0%}): R$ {iss_simulado:,.2f}\n")
                f.write("----------------------------------------------------------\n")
                f.write(f"VALOR FINAL: R$ {valor_final:,.2f}\n")
                f.write("----------------------------------------------------------\n\n")
                f.write("*Documento sem valor fiscal*\n")
            console.print(Panel.fit(f"✅ Simulação salva em [bold green]{filename}[/bold green]", border_style="green"))
        except Exception as e:
            console.print(f"[bold red]❌ Erro ao salvar arquivo: {e}[/bold red]")


def historico_alugueis():
    """Exibe uma tabela com o histórico de todos os aluguéis (ativos e concluídos)"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
        SELECT a.id, c.modelo, c.placa, a.nome_cliente, a.data_aluguel, a.data_devolucao, a.status, a.valor_total, a.km_rodados
        FROM alugueis a JOIN carros c ON a.carro_id = c.id
        ORDER BY a.data_aluguel DESC
    """)
        historico = cursor.fetchall()

    console.rule("[bold blue]📜 HISTÓRICO DE ALUGUÉIS[/bold blue]")
    if not historico:
        console.print(Panel.fit("📭 Nenhum registro de aluguel encontrado.", border_style="yellow"))
        return

    table = Table(box=box.ROUNDED, border_style="blue", header_style="bold blue", show_lines=True)
    table.add_column("Carro", style="white")
    table.add_column("Cliente", style="cyan")
    table.add_column("Data Aluguel", style="dim")
    table.add_column("Data Devolução", style="dim")
    table.add_column("KM Rodados", justify="right", style="bright_white")
    table.add_column("Valor (R$)", justify="right", style="yellow")
    table.add_column("Status", justify="center")

    for _, modelo, placa, cliente, dt_aluguel, dt_devolucao, status, valor_total, km_rodados in historico:
        status_cor = "[green]Concluído[/green]" if status == 'concluido' else "[yellow]Ativo[/yellow]"
        table.add_row(
            f"{modelo} ({placa})",
            cliente,
            dt_aluguel,
            dt_devolucao if dt_devolucao else "---",
            f"{km_rodados:,}" if km_rodados is not None else "---",
            f"{valor_total:,.2f}" if valor_total else "N/A",
            status_cor
        )
    console.print(table)

def exportar_csv():
    """Exporta os dados da tabela 'carros' para um arquivo CSV"""
    output_filename = f'locarent_export_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, modelo, marca, ano, placa, disponivel, data_cadastro FROM carros ORDER BY id")
            rows = cursor.fetchall()
            if not rows:
                console.print(Panel.fit("⚠️ Nenhum dado para exportar.", border_style="yellow"))
                return
        with open(output_filename, 'w', newline='', encoding='utf-8') as csvfile:
            csv_writer = csv.writer(csvfile)
            csv_writer.writerow([description[0] for description in cursor.description])
            csv_writer.writerows(rows)
        console.print(Panel.fit(f"✅ Dados exportados para: [bold green]{output_filename}[/bold green]", border_style="green"))
    except Exception as e:
        console.print(f"[bold red]Erro ao exportar:[/bold red] {e}")


def main():
    """Função principal que executa o loop do menu da aplicação"""
    inicializar_banco()
    definir_tema()
    tela_inicial()
    while True:
        opcao = menu()
        if opcao == "1":
            modelo = Prompt.ask("[bold cyan]Modelo do carro[/bold cyan]")
            marca = Prompt.ask("[bold cyan]Marca[/bold cyan]")
            ano = Prompt.ask("[bold cyan]Ano[/bold cyan]")
            while True:
                placa = Prompt.ask("[bold cyan]Placa (formato ABC1234 ou ABC1D23)[/bold cyan]").strip().upper()
                if re.fullmatch(r'[A-Z]{3}\d[A-Z\d]\d{2}', placa):
                    break
                else:
                    console.print("[bold red]❌ Formato de placa inválido. Use ABC1234 ou ABC1D23.[/bold red]")
            classe = Prompt.ask("[bold cyan]Classe do carro[/bold cyan]", choices=['A', 'B', 'C', 'D', 'E'], default="C")
            valor_compra = Prompt.ask("[bold cyan]Valor de mercado (R$)[/bold cyan]")
            disponivel = Prompt.ask("[bold cyan]Disponível para aluguel? (Sim/Não)[/bold cyan]", choices=["Sim", "Não"], default="Sim")
            cadastrar_carro(modelo, marca, ano, placa, classe, disponivel, valor_compra)
            console.input("\nPressione [bold yellow]Enter[/bold yellow] para voltar...")
        elif opcao == "2":
            listar_carros()
            console.input("\nPressione [bold yellow]Enter[/bold yellow] para voltar...")
        elif opcao == "3":
            excluir_carro()
            console.input("\nPressione [bold yellow]Enter[/bold yellow] para voltar...")
        elif opcao == "4":
            exportar_csv()
            console.input("\nPressione [bold yellow]Enter[/bold yellow] para voltar...")
        elif opcao == "5":
            painel = obter_estatisticas()
            console.print(painel)
            console.input("\nPressione [bold yellow]Enter[/bold yellow] para voltar...")
        elif opcao == "6":
            alugar_carro()
            console.input("\nPressione [bold yellow]Enter[/bold yellow] para voltar...")
        elif opcao == "7":
            devolver_carro()
            console.input("\nPressione [bold yellow]Enter[/bold yellow] para voltar...")
        elif opcao == "8":
            historico_alugueis()
            console.input("\nPressione [bold yellow]Enter[/bold yellow] para voltar...")
        elif opcao == "9":
            editar_disponibilidade()
            console.input("\nPressione [bold yellow]Enter[/bold yellow] para voltar...")
        elif opcao == "10": 
            simular_nfe("Carro Teste", "ABC1D23", "Cliente Exemplo", 750.00, 3, '01/01/2024 10:00:00', '04/01/2024 11:00:00')
            console.input("\nPressione [bold yellow]Enter[/bold yellow] para voltar...")

        elif opcao == "11":
            console.print(Panel.fit("👋 [bold red]Saindo do LoCarent... Até logo![/bold red]", border_style="red"))
            break
        else:
            console.print("[bold red]❌ Opção inválida![/bold red]")
            console.input("\nPressione Enter para tentar novamente...")


if __name__ == "__main__":
    main()