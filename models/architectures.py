"""Exact PyTorch and PennyLane model architectures reconstructed from Q-DruGenius_Development.ipynb.

These classes match the trained checkpoints `best_classical_admet.pt` (Cell 199)
and `best_hybrid_admet.pt` (Cells 206, 207, 208, 218) verbatim.
Do not alter layer names, dimensions, or quantum circuit structure.
"""

import torch
import torch.nn as nn


class ClassicalADMET(nn.Module):
    """Multi-task classical neural network: 2056 -> 512 -> 256 -> 128 -> 22."""

    def __init__(self, input_dim: int = 2056, hidden_dim: int = 512, num_tasks: int = 22):
        super().__init__()
        self.shared = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim, 256),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(256, 128),
            nn.ReLU(),
        )
        self.output = nn.Linear(128, num_tasks)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        features = self.shared(x)
        return self.output(features)


def _create_quantum_torch_layer(n_qubits: int = 8, n_layers: int = 2) -> nn.Module:
    """Create the exact PennyLane TorchLayer used during hybrid model training."""
    import pennylane as qml

    q_device = qml.device("default.qubit", wires=n_qubits)

    @qml.qnode(q_device, interface="torch")
    def quantum_circuit(inputs, weights):
        qml.AngleEmbedding(inputs, wires=range(n_qubits), rotation="Y")
        for layer in range(n_layers):
            for wire in range(n_qubits):
                qml.Rot(
                    weights[layer, wire, 0],
                    weights[layer, wire, 1],
                    weights[layer, wire, 2],
                    wires=wire,
                )
            for wire in range(n_qubits):
                qml.CNOT(wires=[wire, (wire + 1) % n_qubits])

        return tuple(qml.expval(qml.PauliZ(wires=i)) for i in range(n_qubits))

    weight_shapes = {"weights": (n_layers, n_qubits, 3)}
    return qml.qnn.TorchLayer(quantum_circuit, weight_shapes)


class QuantumFeatureLayer(nn.Module):
    """Adapter around PennyLane TorchLayer normalizing output to (batch_size, 8)."""

    def __init__(self, n_qubits: int = 8, n_layers: int = 2):
        super().__init__()
        self.n_qubits = n_qubits
        self.quantum_layer = _create_quantum_torch_layer(
            n_qubits=n_qubits, n_layers=n_layers
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        q_out = self.quantum_layer(x)
        if q_out.ndim == 3:
            q_out = q_out.squeeze(-1).transpose(0, 1)
        elif q_out.ndim == 2 and q_out.shape[0] == self.n_qubits and q_out.shape[1] == x.shape[0]:
            q_out = q_out.transpose(0, 1)
        return q_out


class HybridQuantumADMET(nn.Module):
    """Hybrid classical + 8-qubit variational quantum neural network for 22 ADMET tasks."""

    def __init__(
        self,
        input_dim: int = 2056,
        quantum_dim: int = 8,
        output_dim: int = 22,
        n_layers: int = 2,
    ):
        super().__init__()
        self.classical_branch = nn.Sequential(
            nn.Linear(input_dim, 512),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(512, 256),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(256, 128),
            nn.ReLU(),
        )
        self.quantum_branch = QuantumFeatureLayer(
            n_qubits=quantum_dim, n_layers=n_layers
        )
        self.fusion = nn.Sequential(
            nn.Linear(128 + quantum_dim, 128),
            nn.ReLU(),
            nn.Dropout(0.2),
        )
        self.output_layer = nn.Linear(128, output_dim)

    def forward(self, x_classical: torch.Tensor, x_quantum: torch.Tensor) -> torch.Tensor:
        classical_features = self.classical_branch(x_classical)
        quantum_features = self.quantum_branch(x_quantum)
        combined = torch.cat([classical_features, quantum_features], dim=1)
        fused = self.fusion(combined)
        return self.output_layer(fused)
