from app.models import CAMPOS_FICHA


def calcular_diff(dados_antigos: dict, dados_novos: dict) -> list[dict]:
    """Compara campo a campo e retorna só o que mudou.

    Sempre roda no servidor a partir do estado atual do banco — nunca confia
    em um "histórico" que o cliente tenha enviado, pois isso poderia ser
    forjado.
    """
    alteracoes = []
    for campo in CAMPOS_FICHA:
        valor_antigo = (dados_antigos.get(campo) or "").strip()
        valor_novo = (dados_novos.get(campo) or "").strip()
        if valor_antigo != valor_novo:
            alteracoes.append(
                {
                    "campo": campo,
                    "valor_antigo": valor_antigo or None,
                    "valor_novo": valor_novo or None,
                }
            )
    return alteracoes
