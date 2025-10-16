import hashlib
import torch
from cryptography.fernet import Fernet
import base64

def calculate_hash(data):
    """Calculates SHA256 hash of input data."""
    if isinstance(data, torch.Tensor):
        data = data.detach().cpu().numpy().tobytes()
    elif isinstance(data, dict):
        # For model weights (dict of tensors), convert to a consistent byte string
        sorted_items = sorted(data.items())
        data_bytes = b""
        for k, v in sorted_items:
            data_bytes += k.encode('utf-8')
            data_bytes += v.cpu().numpy().tobytes()
        data = data_bytes
    elif isinstance(data, str):
        data = data.encode('utf-8')
    return hashlib.sha256(data).hexdigest()

def calculate_l2_norm(tensor):
    """Calculates the L2 norm of a tensor."""
    return torch.norm(tensor, p=2).item()

class Cipher:
    def __init__(self, key=None):
        if key is None:
            self.key = Fernet.generate_key()
        else:
            self.key = key
        self.fernet = Fernet(self.key)

    def encrypt(self, data):
        """Encrypts data (e.g., model parameters tensor)"""
        if isinstance(data, torch.Tensor):
            data_bytes = data.cpu().numpy().tobytes()
        else:
            raise TypeError("Data to encrypt must be a torch.Tensor")
        encrypted_data = self.fernet.encrypt(data_bytes)
        return encrypted_data

    def decrypt(self, encrypted_data):
        """Decrypts data back to bytes. Conversion to tensor needs context."""
        decrypted_data = self.fernet.decrypt(encrypted_data)
        return decrypted_data

    def get_key(self):
        return self.key.decode('utf-8')

    @staticmethod
    def from_key_string(key_string):
        return Cipher(key=key_string.encode('utf-8'))
