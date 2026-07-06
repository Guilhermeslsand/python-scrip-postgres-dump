import subprocess
import os
import psycopg2
import re
from dotenv import load_dotenv

# Carrega variáveis do arquivo .env
load_dotenv()

# Configuração do banco remoto e local
REMOTE_DB = os.getenv("REMOTE_DB")
LOCAL_DB = os.getenv("LOCAL_DB")

# Função para extrair informações da URL PostgreSQL
def parse_pg_url(url):
    pattern = r'postgresql:\/\/(.*?):(.*?)@(.*?):(\d+)\/(.*)'
    match = re.match(pattern, url)
    if not match:
        raise ValueError(f"URL inválida: {url}")
    return match.groups()  # user, password, host, port, dbname

# Extrair dados do banco remoto e local
r_user, r_pass, r_host, r_port, r_dbname = parse_pg_url(REMOTE_DB)
l_user, l_pass, l_host, l_port, l_dbname = parse_pg_url(LOCAL_DB)

# Arquivo temporário para dump
dump_file = "dump_backup.dump"

# --- Gerar dump do banco remoto ---
print("📦 Gerando dump do banco remoto...")
dump_cmd = [
    "pg_dump",
    "-h", r_host,
    "-p", r_port,
    "-U", r_user,
    "-Fc",          # formato custom
    "-f", dump_file,
    r_dbname
]

env = os.environ.copy()
env["PGPASSWORD"] = r_pass

subprocess.run(dump_cmd, env=env, check=True)
print("✅ Dump gerado com sucesso!")

# --- Recriar banco local (apaga tudo) ---
print("🧹 Recriando banco local...")
env["PGPASSWORD"] = l_pass

# Ignora erro se o banco não existir
subprocess.run(["dropdb", "-h", l_host, "-p", l_port, "-U", l_user, l_dbname], env=env, check=False)
subprocess.run(["createdb", "-h", l_host, "-p", l_port, "-U", l_user, l_dbname], env=env, check=True)
print("✅ Banco local recriado com sucesso!")

# --- Restaurar schema ---
print("🏗️  Restaurando estrutura (schema)...")
restore_schema_cmd = [
    "/usr/lib/postgresql/17/bin/pg_restore",
    "-h", l_host,
    "-p", l_port,
    "-U", l_user,
    "-d", l_dbname,
    "--schema-only",
    dump_file
]
subprocess.run(restore_schema_cmd, env=env, check=True)
print("✅ Schema restaurado com sucesso!")

# --- Restaurar dados ---
print("💾 Restaurando dados no banco local...")
restore_data_cmd = [
    "/usr/lib/postgresql/17/bin/pg_restore",
    "-h", l_host,
    "-p", l_port,
    "-U", l_user,
    "-d", l_dbname,
    "--data-only",
    "--disable-triggers",
    dump_file
]
subprocess.run(restore_data_cmd, env=env, check=True)
print("✅ Restauração de dados concluída com sucesso!")

print("🎉 Processo finalizado sem erros!")