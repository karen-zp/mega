from flask import Flask, render_template, request
import pandas as pd
from itertools import combinations
import random

app = Flask(__name__)

# =========================
# CARREGAMENTO DOS DADOS
# =========================
df = pd.read_csv("megasena.csv")

numeros_cols = ["n1", "n2", "n3", "n4", "n5", "n6"]
df["conjunto"] = df[numeros_cols].apply(lambda x: frozenset(x), axis=1)

total_concursos = df["concurso"].max()

frequencia = {n: 0 for n in range(1, 61)}
ultimo_concurso = {n: None for n in range(1, 61)}

for _, row in df.iterrows():
    concurso = row["concurso"]
    for n in row[numeros_cols]:
        frequencia[n] += 1
        ultimo_concurso[n] = concurso

atraso = {
    n: total_concursos - ultimo_concurso[n]
    if ultimo_concurso[n] is not None else total_concursos
    for n in range(1, 61)
}

# =========================
# HISTÓRICO DE COMBINAÇÕES
# =========================
historico_sena = set(df["conjunto"])
historico_quina = set()
historico_quadra = set()

for conjunto in historico_sena:
    historico_quina.update(frozenset(c) for c in combinations(conjunto, 5))
    historico_quadra.update(frozenset(c) for c in combinations(conjunto, 4))


# =========================
# GERADOR DE CONJUNTO INÉDITO
# =========================
def gerar_conjunto_inedito(max_tentativas=15000):
    melhor_conjunto = None
    menor_qtd_quadras = float("inf")

    for _ in range(max_tentativas):
        numeros = sorted(random.sample(range(1, 61), 10))

        # Rejeita se tiver qualquer SENA histórica
        if any(frozenset(c) in historico_sena for c in combinations(numeros, 6)):
            continue

        # Rejeita se tiver qualquer QUINA histórica
        if any(frozenset(c) in historico_quina for c in combinations(numeros, 5)):
            continue

        # Conta quadras históricas
        qtd_quadras = sum(
            1 for c in combinations(numeros, 4)
            if frozenset(c) in historico_quadra
        )

        # Atualiza o melhor conjunto
        if qtd_quadras < menor_qtd_quadras:
            menor_qtd_quadras = qtd_quadras
            melhor_conjunto = numeros

            # ótimo absoluto (impossível melhorar)
            if menor_qtd_quadras == 0:
                break

    return melhor_conjunto

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/resultado", methods=["POST"])
def resultado():
    modo = request.form.get("modo")

    # ===== MODO MANUAL =====
    if modo == "manual":
        numeros_usuario = list(map(int, request.form["numeros"].split()))

        if len(set(numeros_usuario)) != 10 or any(n < 1 or n > 60 for n in numeros_usuario):
            return "Entrada inválida. Use 10 números distintos entre 1 e 60."

    # ===== MODO SIMULADOR =====
    else:
        numeros_usuario = gerar_conjunto_inedito()
        if numeros_usuario is None:
            return "Não foi possível gerar um conjunto inédito."

    # Combinações do usuário
    sena_usuario = [frozenset(c) for c in combinations(numeros_usuario, 6)]
    quina_usuario = [frozenset(c) for c in combinations(numeros_usuario, 5)]
    quadra_usuario = [frozenset(c) for c in combinations(numeros_usuario, 4)]

    sena_repetidas = [sorted(c) for c in sena_usuario if c in historico_sena]
    quina_repetidas = [sorted(c) for c in quina_usuario if c in historico_quina]
    quadra_repetidas = [sorted(c) for c in quadra_usuario if c in historico_quadra]

    numeros_info = [
        {
            "numero": n,
            "freq": frequencia[n],
            "atraso": atraso[n]
        }
        for n in sorted(numeros_usuario)
    ]

    tabela_completa = [
        {
            "numero": n,
            "freq": frequencia[n],
            "atraso": atraso[n]
        }
        for n in range(1, 61)
    ]

    return render_template(
        "resultado.html",
        numeros=numeros_info,
        sena=sena_repetidas,
        quina=quina_repetidas,
        quadra=quadra_repetidas,
        tabela=tabela_completa
    )


if __name__ == "__main__":
    app.run(debug=True)
