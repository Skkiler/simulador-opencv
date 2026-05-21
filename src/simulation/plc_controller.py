"""Controlador lógico virtual da célula industrial.

Este módulo separa sinais de automação da interface Qt. A tela Ladder deve apenas
renderizar contatos/bobinas a partir destas tags, como uma IHM lendo um CLP.
"""
from __future__ import annotations

from dataclasses import dataclass, fields


@dataclass(slots=True)
class PlcTags:
    """Tags lógicas da célula: CLP automação + CLP bancada humana."""

    # CLP automação / OpenCV
    S_ENTRADA: bool = False
    S_PESO_POS: bool = False
    T_PESAGEM_DN: bool = False
    MASSA_OK: bool = False
    MASSA_NG: bool = False
    Q_MOTOR: bool = False
    Q_CAMERA_TRIGGER: bool = False
    VISION_BUSY: bool = False
    VISION_DONE: bool = False
    VISION_OK: bool = False
    VISION_NG: bool = False
    Q_REJEITA: bool = False
    Q_APROVA: bool = False
    FALHA_VISAO: bool = False
    PECA_FINALIZADA: bool = False

    # CLP bancada humana
    H_FILA_HUMANA: bool = False
    H_POSTO_LIVRE: bool = False
    H_POSTO_OCUPADO: bool = False
    H_PECA_CHEGANDO: bool = False
    H_ANALISANDO: bool = False
    H_DECISAO: bool = False
    H_DECISAO_OK: bool = False
    H_DECISAO_NG: bool = False
    H_FADIGA_ALTA: bool = False
    H_PAUSA_RECUPERACAO: bool = False

    # Aliases didáticos para a UI Ladder.
    @property
    def machine_queue_waiting(self) -> bool:
        return self.S_ENTRADA

    @property
    def machine_lane_free(self) -> bool:
        return self.Q_MOTOR or self.S_ENTRADA

    @property
    def motor_main(self) -> bool:
        return self.Q_MOTOR

    @property
    def machine_transport(self) -> bool:
        return self.Q_MOTOR and not (self.S_PESO_POS or self.Q_CAMERA_TRIGGER)

    @property
    def sensor_peso(self) -> bool:
        return self.S_PESO_POS

    @property
    def peso_ok(self) -> bool:
        return self.MASSA_OK

    @property
    def camera_start(self) -> bool:
        return self.Q_CAMERA_TRIGGER

    @property
    def opencv_busy(self) -> bool:
        return self.VISION_BUSY

    @property
    def opencv_done(self) -> bool:
        return self.VISION_DONE

    @property
    def decision_ok(self) -> bool:
        return self.VISION_OK and self.Q_APROVA

    @property
    def reject_gate(self) -> bool:
        return self.Q_REJEITA

    @property
    def human_queue_waiting(self) -> bool:
        return self.H_FILA_HUMANA

    @property
    def human_post_free(self) -> bool:
        return self.H_POSTO_LIVRE

    @property
    def human_feed(self) -> bool:
        return self.H_PECA_CHEGANDO

    @property
    def human_arrived(self) -> bool:
        return self.H_PECA_CHEGANDO

    @property
    def human_busy(self) -> bool:
        return self.H_POSTO_OCUPADO

    @property
    def human_decision(self) -> bool:
        return self.H_DECISAO

    @property
    def human_approve(self) -> bool:
        return self.H_DECISAO_OK

    @property
    def human_reject(self) -> bool:
        return self.H_DECISAO_NG


class PlcController:
    """Mantém tags instantâneas e retenção visual curta para pulsos."""

    def __init__(self, hold_s: float = 0.40):
        self.tags = PlcTags()
        self.visible = PlcTags()
        self._hold_s = max(0.25, min(0.60, float(hold_s)))
        self._timers = {f.name: 0.0 for f in fields(PlcTags)}

    def reset(self) -> None:
        self.tags = PlcTags()
        self.visible = PlcTags()
        self._timers = {f.name: 0.0 for f in fields(PlcTags)}

    def update(self, raw: PlcTags, dt: float) -> PlcTags:
        """Atualiza tags reais e tags visíveis com retenção de pulsos.

        A retenção existe só para apresentação. A lógica real usa ``tags``.
        """
        self.tags = raw
        out = PlcTags()
        dt_eff = max(0.0, float(dt))
        for f in fields(PlcTags):
            name = f.name
            value = bool(getattr(raw, name))
            if value:
                self._timers[name] = self._hold_s
                setattr(out, name, True)
            else:
                self._timers[name] = max(0.0, self._timers[name] - dt_eff)
                setattr(out, name, self._timers[name] > 0.0)
        self.visible = out
        return out
