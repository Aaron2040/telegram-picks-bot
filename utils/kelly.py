# utils/kelly.py
# Motor de cálculo basado en el Criterio de Kelly para gestión de banca

"""
Criterio de Kelly
─────────────────
La fórmula de Kelly determina la fracción óptima `f*` de la banca a apostar
para maximizar el crecimiento geométrico del capital a largo plazo:

    f* = (b·p − q) / b

donde:
    b = cuota_decimal − 1    (ganancia neta por unidad apostada)
    p = probabilidad de ganar (expresada entre 0 y 1)
    q = 1 − p                (probabilidad de perder)

Referencia: J. L. Kelly Jr., "A New Interpretation of Information Rate" (1956).

IMPORTANTE: Usamos fracciones del Kelly para proteger la banca ante errores
de estimación de la confianza (problema conocido como «over-betting»).
"""

from dataclasses import dataclass
from typing import NamedTuple


# ──────────────────────────────────────────────
# Constantes de riesgo
# ──────────────────────────────────────────────

RISK_PROFILES = {
    "bajo":  {"kelly_fraction": 0.25, "max_pct": 0.03},   # ¼ Kelly, tope 3%
    "medio": {"kelly_fraction": 0.50, "max_pct": 0.05},   # ½ Kelly, tope 5%
    "alto":  {"kelly_fraction": 1.00, "max_pct": 0.08},   # Kelly completo, tope 8%
}

RISK_LABELS = {
    "bajo":  "🟢 Bajo riesgo",
    "medio": "🟡 Medio riesgo",
    "alto":  "🔴 Alto riesgo",
}


class BetSuggestion(NamedTuple):
    """Sugerencia de apuesta para un nivel de riesgo específico."""
    risk_level: str        # "bajo" | "medio" | "alto"
    amount: float          # Monto en dólares a apostar
    pct_of_bankroll: float # Porcentaje de la banca
    expected_profit: float # Ganancia neta esperada si gana
    kelly_raw: float       # Fracción de Kelly pura (sin ajuste)


@dataclass
class PickAnalysis:
    """Análisis completo de un pick con sugerencias por nivel de riesgo."""
    odds: float
    confidence: float          # 0..100
    edge: float                # Ventaja matemática (puede ser negativa)
    expected_value: float      # EV por cada $1 apostado
    long_term_roi: float       # ROI esperado a largo plazo (%)
    suggestions: dict[str, BetSuggestion]
    verdict: str               # "✅ Ventaja positiva" | "⚠️ Sin ventaja"


def kelly_fraction(odds: float, confidence: float) -> float:
    """
    Calcula la fracción de Kelly pura.

    Args:
        odds: Cuota decimal (ej. 2.10)
        confidence: Confianza del tipster en % (0-100)

    Returns:
        Fracción óptima de Kelly (entre 0 y 1). Si el resultado es negativo,
        retorna 0 (no apostar).
    """
    p = confidence / 100.0   # Probabilidad de ganar
    q = 1.0 - p              # Probabilidad de perder
    b = odds - 1.0           # Ganancia neta por unidad

    if b <= 0:
        return 0.0

    f = (b * p - q) / b
    return max(0.0, f)


def expected_value(odds: float, confidence: float) -> float:
    """
    Calcula el Valor Esperado (EV) por cada $1 apostado.

    EV > 0 → apuesta con ventaja matemática (value bet)
    EV < 0 → apuesta sin ventaja (a evitar)
    """
    p = confidence / 100.0
    b = odds - 1.0
    return (b * p) - (1.0 - p)


def long_term_roi(odds: float, confidence: float) -> float:
    """
    ROI esperado a largo plazo usando Kelly fraccional (½ Kelly).
    Aproximación: ROI% = EV / (½ Kelly) cuando f > 0.
    """
    ev = expected_value(odds, confidence)
    f_half = kelly_fraction(odds, confidence) * 0.5
    if f_half <= 0:
        return 0.0
    # El ROI por apuesta es EV relativo a lo apostado
    return (ev / f_half) * 100 if f_half > 0 else 0.0


def suggest_bets(bankroll: float, odds: float, confidence: float) -> PickAnalysis:
    """
    Genera sugerencias de apuesta personalizadas según el Criterio de Kelly.

    Args:
        bankroll: Banca actual del usuario en USD
        odds: Cuota decimal del pick (ej. 2.10)
        confidence: Nivel de confianza del tipster (0-100)

    Returns:
        PickAnalysis con sugerencias para bajo, medio y alto riesgo.
    """
    f_raw = kelly_fraction(odds, confidence)
    ev = expected_value(odds, confidence)
    roi = long_term_roi(odds, confidence)
    edge = ev  # edge = EV normalizado

    suggestions: dict[str, BetSuggestion] = {}

    for level, profile in RISK_PROFILES.items():
        # Fracción ajustada = Kelly_puro × factor_riesgo, con tope máximo
        f_adjusted = f_raw * profile["kelly_fraction"]
        f_capped = min(f_adjusted, profile["max_pct"])

        amount = round(bankroll * f_capped, 2)
        pct = f_capped * 100
        expected_profit = round(amount * (odds - 1), 2) if amount > 0 else 0.0

        suggestions[level] = BetSuggestion(
            risk_level=level,
            amount=amount,
            pct_of_bankroll=pct,
            expected_profit=expected_profit,
            kelly_raw=f_raw,
        )

    verdict = "✅ *Value bet* — ventaja matemática positiva" if ev > 0 else "⚠️ Sin ventaja estadística clara"

    return PickAnalysis(
        odds=odds,
        confidence=confidence,
        edge=edge,
        expected_value=ev,
        long_term_roi=roi,
        suggestions=suggestions,
        verdict=verdict,
    )


def format_bankroll_suggestion(
    analysis: PickAnalysis,
    bankroll: float,
    currency: str = "$",
    currency_code: str = "USD",
    lang: str = "es",
    pick_id: int | None = None,
    description: str = "",
) -> str:
    """
    Genera el mensaje formateado en el idioma y moneda del usuario.
    """
    from utils.i18n import get_string

    s = analysis.suggestions
    pick_ref = f"Pick #{pick_id}" if pick_id else "Pick"

    header = get_string(lang, "pick_new_header")
    odds_conf = get_string(lang, "pick_odds_conf", odds=analysis.odds, confidence=analysis.confidence)
    sug_title = get_string(lang, "pick_suggestion_for_bankroll", currency_symbol=currency, currency_code=currency_code, bankroll=bankroll)

    lines = [
        header,
        f"{'━' * 24}",
    ]

    if description:
        lines.append(f"📋 {description}\n")

    lines += [
        odds_conf,
        f"📈 EV: *{'+' if analysis.expected_value >= 0 else ''}{analysis.expected_value*100:.1f}%*",
        f"\n{analysis.verdict}",
        f"\n{'━' * 24}",
        f"{sug_title}\n",
    ]

    risk_keys = {
        "bajo": "risk_low",
        "medio": "risk_medium",
        "alto": "risk_high",
    }

    for level in ["bajo", "medio", "alto"]:
        bet = s[level]
        label = get_string(lang, risk_keys[level])
        if bet.amount <= 0:
            no_bet_text = get_string(lang, "risk_no_bet")
            lines.append(f"{label}: {no_bet_text}")
        else:
            pct_text = f"_{bet.pct_of_bankroll:.1f}%_"
            lines.append(f"{label}: *{currency}{bet.amount:,.2f}*  ({pct_text})")
            profit_text = get_string(lang, "potential_profit", currency_symbol=currency, amount=bet.expected_profit)
            lines.append(profit_text)

    lines += [
        f"\n{'━' * 24}",
        f"_🆔 {pick_ref}_",
    ]

    return "\n".join(lines)


def format_result_summary(
    pick_description: str,
    result: str,             # "win" | "loss"
    odds: float,
    risk_level: str,
    bet_amount: float,
    new_bankroll: float,
    bankroll_change: float,
    currency: str = "$",
    lang: str = "es",
) -> str:
    """Genera el mensaje de resultado/actualización de banca localizado."""
    from utils.i18n import get_string

    risk_keys = {"bajo": "risk_low", "medio": "risk_medium", "alto": "risk_high"}
    level_label = get_string(lang, risk_keys.get(risk_level, "risk_medium"))

    if result == "win":
        profit = round(bet_amount * (odds - 1), 2)
        emoji = "🎉"
        result_text = get_string(lang, "result_won", currency_symbol=currency, profit=profit)
    else:
        loss = bet_amount
        emoji = "😔"
        result_text = get_string(lang, "result_lost", currency_symbol=currency, loss=loss)

    change_sign = "+" if bankroll_change >= 0 else ""
    old_b = new_bankroll - bankroll_change
    header = get_string(lang, "result_header", emoji=emoji)
    b_updated = get_string(
        lang,
        "result_bankroll_updated",
        currency_symbol=currency,
        old_b=old_b,
        sign=change_sign,
        change=bankroll_change,
        new_b=new_bankroll,
    )

    return (
        f"{header}\n"
        f"{'━' * 22}\n"
        f"📋 {pick_description}\n"
        f"🎯 Cuota: *{odds:.2f}* | {level_label}\n"
        f"💵 {currency}{bet_amount:,.2f}\n\n"
        f"✅ {result_text}\n\n"
        f"{b_updated}\n"
        f"{'━' * 22}"
    )
