import torch
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset
import numpy as np
import pickle
import torchvision
import torchvision.transforms as transforms
from models.model import SimpleModel, get_model_parameters, set_model_parameters
from hospitals.utils import calculate_hash, calculate_l2_norm, Cipher

class HospitalClient:
    def __init__(self, client_id, data_index_start, data_index_end, encryption_key=None):
        self.client_id = client_id
        self.data_index_start = data_index_start
        self.data_index_end = data_index_end
        self.model = SimpleModel()
        self.local_data = self._load_data()
        self.cipher = Cipher(key=encryption_key.encode('utf-8')) if encryption_key else Cipher()
        self.data_size = len(self.local_data.dataset)

    def _load_data(self):
        transform = transforms.Compose([
            transforms.ToTensor(),
            transforms.Normalize((0.1307,), (0.3081,))
        ])
        
        # Download MNIST dataset
        full_train_dataset = torchvision.datasets.MNIST('./data', train=True, download=True, transform=transform)
        
        # Create a subset for this hospital
        indices = list(range(self.data_index_start, self.data_index_end))
        subset_dataset = torch.utils.data.Subset(full_train_dataset, indices)
        
        return DataLoader(subset_dataset, batch_size=32, shuffle=True)

    def get_encryption_key(self):
        return self.cipher.get_key()

    def local_train(self, global_model_weights, epochs):
        self.model.load_state_dict(global_model_weights)
        optimizer = optim.SGD(self.model.parameters(), lr=0.01)
        criterion = torch.nn.CrossEntropyLoss()

        initial_params = get_model_parameters(self.model).clone().detach()

        self.model.train()
        for epoch in range(epochs):
            for batch_idx, (data, target) in enumerate(self.local_data):
                optimizer.zero_grad()
                output = self.model(data)
                loss = criterion(output, target)
                loss.backward()
                optimizer.step()
        
        final_params = get_model_parameters(self.model).clone().detach()
        delta_i = final_params - initial_params
        return delta_i

    def generate_proof(self, delta_i):
        delta_hash = calculate_hash(delta_i)
        l2_norm = calculate_l2_norm(delta_i)
        return {"hash": delta_hash, "l2_norm": l2_norm}

    def encrypt_update(self, delta_i):
        return self.cipher.encrypt(delta_i)

    def submit_update(self, ciphertext_i, proof_i):
        # This method would typically send data to the aggregator
        # For simulation, it will return the data to the caller (simulation/run.py)
        return {"client_id": self.client_id, "ciphertext": ciphertext_i, "proof": proof_i, "data_size": self.data_size}
