"""Interface Streamlit do TaskFlow."""

import os
from html import escape
from pathlib import Path
from sqlite3 import Row

import streamlit as st

from database import PRIORITIES, TaskStore

ROOT = Path(__file__).resolve().parent
DEFAULT_DB = ROOT / "data" / "taskflow.sqlite3"
STATUS_FILTERS = ("Todas", "Pendentes", "Concluídas")
PRIORITY_CLASSES = {"Baixa": "", "Média": "tf-priority-medium", "Alta": "tf-priority-high"}


def show_metrics(tasks: list[Row]) -> None:
    """Calcula os indicadores usando todas as tarefas do banco."""
    total = len(tasks)
    completed = sum(task["completed"] for task in tasks)
    rate = round(100 * completed / total) if total else 0
    metrics = (
        ("Total de tarefas", total),
        ("Pendentes", total - completed),
        ("Concluídas", completed),
        ("Taxa de conclusão", f"{rate}%"),
    )
    cards = "".join(
        f'<div class="tf-metric"><span>{label}</span><strong>{value}</strong></div>'
        for label, value in metrics
    )
    st.html(f"""
        <div class="tf-metrics">{cards}</div>
        <progress class="tf-progress" value="{rate}" max="100"
            aria-label="Taxa de conclusão">{rate}%</progress>
    """)


def finish_action(message: str) -> None:
    # O Streamlit roda o script novamente após a interação. O estado de sessão
    # mantém a mensagem até a interface ler e exibir o resultado da ação.
    st.session_state["feedback"] = message
    st.rerun()


@st.dialog("Nova tarefa", on_dismiss="rerun")
def add_task(store: TaskStore) -> None:
    show_form(store)


@st.dialog("Editar tarefa", on_dismiss="rerun")
def edit_task(store: TaskStore, task: Row) -> None:
    show_form(store, task)


def show_form(store: TaskStore, task: Row | None = None) -> None:
    # O formulário agrupa os campos e envia os valores juntos quando é salvo.
    form_key = f"edit-{task['id']}" if task is not None else "add"
    with st.form(form_key):
        title = st.text_input("Título", value=task["title"] if task is not None else "")
        description = st.text_area(
            "Descrição (opcional)", value=task["description"] if task is not None else ""
        )
        priority = st.selectbox(
            "Prioridade",
            PRIORITIES,
            index=PRIORITIES.index(task["priority"]) if task is not None else 1,
        )
        submitted = st.form_submit_button("Salvar tarefa", type="primary", width="stretch")

    if not submitted:
        return

    try:
        if task is None:
            store.add(title, description, priority)
            finish_action("Tarefa adicionada.")
        else:
            updated = store.edit(task["id"], title, description, priority)
            finish_action("Tarefa atualizada." if updated else "A tarefa já foi removida.")
    except ValueError as error:
        st.error(str(error))


@st.dialog("Excluir tarefa", on_dismiss="rerun")
def confirm_delete(store: TaskStore, task: Row) -> None:
    st.text(task["title"])
    cancel, confirm = st.columns(2)
    if cancel.button("Cancelar", width="stretch"):
        st.rerun()
    if confirm.button("Excluir tarefa", type="primary", width="stretch"):
        removed = store.delete(task["id"])
        finish_action("Tarefa excluída." if removed else "A tarefa já foi removida.")


def show_task(store: TaskStore, task: Row) -> None:
    task_id = task["id"]
    completed = bool(task["completed"])
    with st.container(border=True):
        content, actions = st.columns([3, 2], vertical_alignment="center")
        with content:
            # O escape permite mostrar o texto digitado em HTML com segurança.
            title = escape(task["title"])
            description = escape(task["description"])
            title_style = "tf-done" if completed else ""
            status = "Concluída" if completed else "Pendente"
            priority = task["priority"]
            description_html = (
                f'<p class="tf-description">{description}</p>' if description else ""
            )
            st.html(f"""
                <strong class="tf-task-title {title_style}">{title}</strong>
                <span class="tf-priority {PRIORITY_CLASSES[priority]}">{priority}</span>
                <span class="tf-status">{status}</span>
                {description_html}
            """)
        with actions:
            # Chaves com o ID distinguem os botões de tarefas diferentes.
            with st.container(horizontal=True, horizontal_alignment="right", gap="small"):
                label = "Reabrir" if completed else "Concluir"
                if st.button(label, key=f"complete-{task_id}"):
                    changed = store.set_completed(task_id, not completed)
                    message = "Tarefa reaberta." if completed else "Tarefa concluída."
                    finish_action(message if changed else "A tarefa já foi removida.")
                if st.button("Editar", key=f"edit-button-{task_id}"):
                    edit_task(store, task)
                if st.button("Excluir", key=f"delete-{task_id}"):
                    confirm_delete(store, task)


def main() -> None:
    st.set_page_config(page_title="TaskFlow", page_icon="✅", layout="wide")
    st.html(ROOT / "style.css")
    store = TaskStore(Path(os.environ.get("TASKFLOW_DB_PATH", DEFAULT_DB)))

    st.html("""
        <div class="tf-brand"><span class="tf-mark" aria-hidden="true">✓</span>TaskFlow</div>
        <div class="tf-hero">
            <h1>Seu painel de tarefas</h1>
            <p>Organize suas prioridades e acompanhe o que você já concluiu.</p>
        </div>
    """)
    tasks = store.list_tasks()
    show_metrics(tasks)

    if feedback := st.session_state.pop("feedback", None):
        st.toast(feedback)

    heading, create = st.columns([3, 1], vertical_alignment="center")
    with heading:
        st.header("Minhas tarefas")
    with create:
        if st.button("Nova tarefa", type="primary", icon=":material/add:", width="stretch"):
            add_task(store)

    selected = st.radio(
        "Filtrar por status", STATUS_FILTERS, horizontal=True, label_visibility="collapsed"
    )
    visible = tasks
    if selected != "Todas":
        completed = selected == "Concluídas"
        visible = [task for task in tasks if bool(task["completed"]) == completed]

    for task in visible:
        show_task(store, task)
    if not tasks:
        st.info("Nenhuma tarefa cadastrada. Use “Nova tarefa” para começar.")
    elif not visible:
        st.info("Nenhuma tarefa com este status.")


if __name__ == "__main__":
    main()
