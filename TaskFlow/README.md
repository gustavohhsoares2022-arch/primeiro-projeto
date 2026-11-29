# TaskFlow

TaskFlow é um gerenciador de tarefas pessoal feito em Python, com uma interface escura e responsiva em Streamlit e armazenamento local em SQLite.

Você pode cadastrar, editar e excluir tarefas, marcar como concluídas e reabrir quando necessário. Cada tarefa tem um título, uma descrição opcional e prioridade baixa, média ou alta. A lista pode mostrar todas as tarefas, só as pendentes ou só as concluídas.

O painel mostra o total de tarefas, as pendências, as concluídas e a taxa de conclusão. A taxa é calculada dividindo o número de concluídas pelo total e multiplicando por 100. O filtro altera apenas a lista. Quando o banco está vazio, a taxa é de 0%.

## Instalação e execução

Você precisa de Python 3.11 ou superior. Abra um terminal na pasta que contém o arquivo `app.py`.

1. Crie um ambiente virtual para instalar as dependências do projeto.

   ```bash
   python -m venv .venv
   ```

2. Ative o ambiente. No Windows (PowerShell), execute:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

   No macOS ou Linux, execute:

   ```bash
   source .venv/bin/activate
   ```

3. Instale as dependências e inicie a aplicação.

   ```bash
   python -m pip install -r requirements.txt
   python -m streamlit run app.py
   ```

O Streamlit abre a interface no navegador. Se a aba não abrir, acesse `http://localhost:8501`. Para parar o servidor, pressione `Ctrl+C` no terminal. Em sistemas em que o executável se chama `python3`, use `python3 -m venv .venv` no primeiro passo.

Na primeira execução, o TaskFlow cria `data/taskflow.sqlite3`. As tarefas ficam nesse arquivo mesmo depois que o servidor é encerrado. Para fazer uma cópia dos dados, encerre o aplicativo e copie o arquivo SQLite.

## Como o projeto funciona

| Arquivo | Responsabilidade |
| --- | --- |
| `app.py` | Monta a interface, recebe os cliques e calcula os indicadores. |
| `database.py` | Cria a tabela e implementa leitura, cadastro, edição, conclusão e exclusão. |
| `style.css` e `.streamlit/config.toml` | Definem o visual, a adaptação a telas estreitas e o tema escuro. |
| `requirements.txt` | Informa ao pip qual versão do Streamlit instalar. |
| `tests/` | Verifica o comportamento do banco e da interface. |

- **Módulos.** Um módulo é um arquivo Python que pode ser importado. A interface importa a classe `TaskStore` de `database.py`. Assim, é possível testar o banco sem abrir a interface.
- **SQLite.** O módulo `sqlite3` já faz parte do Python. Ele executa comandos SQL em um arquivo local. Os marcadores `?` recebem os valores digitados pelo usuário, como o título, separadamente do comando.
- **Transações.** Ao sair com sucesso do bloco `with connection`, o SQLite confirma as alterações pendentes. Se ocorrer uma exceção nesse bloco, ele desfaz essas alterações. A conexão é fechada ao fim de cada operação.
- **Streamlit.** A interface é escrita em Python. Interações podem disparar uma nova execução do script, que consulta o banco e atualiza o painel. Os formulários enviam seus campos juntos, e `st.session_state` guarda temporariamente a mensagem de confirmação entre execuções.
- **Testes isolados.** Os testes criam arquivos SQLite temporários. A biblioteca `unittest` faz as verificações e o `AppTest` do Streamlit simula cliques e preenchimento de formulários.

## Testes

Depois de ativar o ambiente virtual e instalar as dependências, execute:

```bash
python -m unittest discover -s tests -v
```
