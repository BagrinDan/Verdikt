import asyncio
from loguru import logger
import os

from app.core.exceptions.git_branch_exception import GitBranchNotFoundError
from app.helper.branch_switcher import switch

# Проверяет если бранч существует. Возвращает true если да
# и очевидно на false если нет

async def check_remote_branch_exists(repo_url: str, branch: str) -> bool:

    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"      # Запрещает текстовый ввод пароля в терминал
    env["GIT_ASKPASS"] = ""               # Отключает внешние программы запроса пароля (включая окна VS Code)
    env["GIT_CREDENTIAL_HELPER"] = ""     # Отключает системные креденшалы

    # Формируем гит команду
    check_branch_cmd = ["git", "ls-remote", "--heads", 
                        repo_url, 
                        branch
                    ]

    # Запускаем команду 
    proc_check = await asyncio.create_subprocess_exec(
        *check_branch_cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        env=env
    )
    
    stdout, stderr = await proc_check.communicate()

    output_str = stdout.decode("utf-8").strip()
    error_str = stderr.decode("utf-8").strip()

    logger.info(f"[INFO | GitBrancCheck] Stdout : {output_str}, Stderr: {error_str}")

    if proc_check.returncode != 0 or not output_str:
        return False

    return True


# Возвращает рабочий бранч: заданный, либо main <-> master (если одного из них нет).
# Иначе кидает GitBranchNotFoundError (его превращает в 404 обработчик в main.py)

async def resolve_branch(repo_url: str, branch: str) -> str:
    if await check_remote_branch_exists(repo_url, branch):
        return branch

    if branch in ("main", "master"):
        return switch(branch)

    raise GitBranchNotFoundError(
        message=f"In this repo there is not branch: {branch}",
        repo_url=repo_url,
        branch=branch,
    )
