"""Tests fuer die Ausloese-Logik des Warndialogs.

evaluate_trigger ist bewusst eine reine Funktion, damit sie ohne Fenster
und ohne echten IdleMonitor pruefbar ist.
"""

from ui.main_window import (
    ACTIVE_THRESHOLD_SECONDS,
    WARNING_LEAD_SECONDS,
    evaluate_trigger,
)

LIMIT = 180 * 60  # 3 Stunden in Sekunden
TRIGGER = LIMIT - WARNING_LEAD_SECONDS


def test_no_warning_well_below_limit():
    warn, fired = evaluate_trigger(60.0, LIMIT, action_fired=False)
    assert warn is False
    assert fired is False


def test_no_warning_one_second_before_trigger():
    warn, _ = evaluate_trigger(TRIGGER - 1, LIMIT, action_fired=False)
    assert warn is False


def test_warns_exactly_at_trigger():
    warn, _ = evaluate_trigger(TRIGGER, LIMIT, action_fired=False)
    assert warn is True


def test_warns_past_trigger():
    warn, _ = evaluate_trigger(TRIGGER + 30, LIMIT, action_fired=False)
    assert warn is True


def test_does_not_warn_again_after_firing():
    """Kern des Bugs: schlaegt die Power-Aktion fehl, bleibt die Idle-Zeit
    hoch. Ohne Sperre entstuende alle 60s ein neuer Dialog."""
    warn, fired = evaluate_trigger(TRIGGER + 120, LIMIT, action_fired=True)
    assert warn is False
    assert fired is True


def test_stays_locked_while_user_remains_idle():
    """Ueber mehrere Ticks hinweg darf kein zweiter Dialog entstehen."""
    fired = True
    for idle in (TRIGGER, TRIGGER + 60, TRIGGER + 600, TRIGGER + 6000):
        warn, fired = evaluate_trigger(idle, LIMIT, fired)
        assert warn is False, f"unerwartete zweite Warnung bei idle={idle}"


def test_rearms_once_user_is_active_again():
    warn, fired = evaluate_trigger(0.0, LIMIT, action_fired=True)
    assert fired is False, "Nutzeraktivitaet muss wieder scharf schalten"
    assert warn is False

    # ...und danach darf wieder gewarnt werden
    warn, _ = evaluate_trigger(TRIGGER, LIMIT, fired)
    assert warn is True


def test_activity_threshold_boundary():
    _, fired = evaluate_trigger(
        ACTIVE_THRESHOLD_SECONDS - 0.01, LIMIT, action_fired=True
    )
    assert fired is False, "knapp unter der Schwelle gilt als aktiv"

    _, fired = evaluate_trigger(ACTIVE_THRESHOLD_SECONDS, LIMIT, action_fired=True)
    assert fired is True, "auf der Schwelle gilt noch als inaktiv"


def test_full_cycle_idle_fire_wake_idle_fire():
    """Realistischer Ablauf: warnen -> ausloesen -> Nutzer zurueck -> erneut."""
    fired = False

    warn, fired = evaluate_trigger(TRIGGER, LIMIT, fired)
    assert warn is True
    fired = True  # entspricht on_warning_action()

    warn, fired = evaluate_trigger(TRIGGER + 60, LIMIT, fired)
    assert warn is False

    warn, fired = evaluate_trigger(0.5, LIMIT, fired)  # Nutzer bewegt Maus
    assert warn is False
    assert fired is False

    warn, fired = evaluate_trigger(TRIGGER, LIMIT, fired)
    assert warn is True
