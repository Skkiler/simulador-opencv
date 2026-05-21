from src.simulation.plc_controller import PlcController, PlcTags


def test_plc_retencao_visual_pulso():
    plc = PlcController(hold_s=0.30)
    plc.update(PlcTags(S_ENTRADA=True), dt=0.05)
    assert plc.visible.S_ENTRADA is True

    plc.update(PlcTags(S_ENTRADA=False), dt=0.10)
    # Ainda visível por retenção.
    assert plc.visible.S_ENTRADA is True

    plc.update(PlcTags(S_ENTRADA=False), dt=0.40)
    assert plc.visible.S_ENTRADA is False
