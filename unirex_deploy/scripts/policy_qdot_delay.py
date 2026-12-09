"""Policy-tick-only observation delay; never used in the motor control path."""
from collections import deque
import numpy as np


class PolicyQdotDelay:
    def __init__(self, steps):
        if not isinstance(steps, int) or steps < 0:
            raise ValueError('qdot delay steps must be a nonnegative integer')
        self.steps = steps
        self.history = deque(maxlen=max(1, steps))

    def sample(self, current, feedback_rx):
        current = np.asarray(current, dtype=np.float32).copy()
        stamps = np.asarray(feedback_rx, dtype=float).copy()
        if not np.all(np.isfinite(current)) or not np.all(np.isfinite(stamps)):
            raise ValueError('nonfinite qdot or source timestamp')
        if not self.history:
            self.history.extend((current.copy(), stamps.copy()) for _ in range(self.steps))
        result = (current, stamps) if self.steps == 0 else self.history[0]
        self.history.append((current, stamps))
        return result[0].copy(), result[1].copy()


class OutputVelocity:
    """Differentiate the policy-tick samples using each drive's feedback time."""
    def __init__(self):
        self.previous = None

    def sample(self, position, feedback_rx):
        q = np.asarray(position, dtype=float)
        stamp = np.asarray(feedback_rx, dtype=float)
        if not (np.isfinite(q).all() and np.isfinite(stamp).all()):
            raise ValueError("Nonfinite output encoder sample")
        if self.previous is None:
            self.previous = q.copy()
            self.stamp = stamp.copy()
            self.velocity = np.zeros_like(q)
        dt = stamp - self.stamp
        if (dt < 0).any():
            raise ValueError("Output encoder timestamp moved backwards")
        fresh = dt > 0
        delta = q[fresh] - self.previous[fresh]
        self.velocity[fresh] = np.arctan2(np.sin(delta), np.cos(delta)) / dt[fresh]
        self.previous[fresh] = q[fresh]
        self.stamp[fresh] = stamp[fresh]
        return self.velocity.copy()
