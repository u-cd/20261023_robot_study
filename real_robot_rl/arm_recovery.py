"""Keep commanded angles in PC memory across USB reconnections."""
from ui.arm import ArmConnection


class RecoverableArmConnection(ArmConnection):
    def __init__(self):
        super().__init__()
        self.recovery_angles = None

    def action(self, data):
        # 通信が切れたSTEPは実行済みか不明。再送せず、送信先角度を復帰用に保持する。
        with self.lock:
            previous = self.recovery_angles.copy() if self.recovery_angles else None
            if self.recovery_angles is not None:
                joint = data.get('joint', 0) - 1
                if data.get('action') == 'step' and 0 <= joint < 5:
                    self.recovery_angles[joint] = max(0, min(180,
                        self.recovery_angles[joint] + (1 if data['direction'] == '+' else -1)))
                elif data.get('action') == 'start' and 0 <= joint < 5:
                    self.recovery_angles[joint] = data['angle']
            try:
                result = super().action(data)
            except ValueError:
                self.recovery_angles = previous
                raise
            if data.get('action') != 'connect' and result.get('connected'):
                joints = sorted(result['joints'], key=lambda j: j['joint'])
                # 再起動直後のOFF関節の初期値で保存角度を上書きしない。
                if self.recovery_angles is None:
                    if all(j['active'] for j in joints):
                        self.recovery_angles = [j['target'] for j in joints]
                else:
                    for index, joint in enumerate(joints):
                        if joint['active']:
                            self.recovery_angles[index] = joint['target']
            result['recovery_angles'] = self.recovery_angles.copy() if self.recovery_angles else None
            return result
