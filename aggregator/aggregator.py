import torch
import numpy as np
from models.model import SimpleModel, get_model_parameters, set_model_parameters
from hospitals.utils import calculate_hash, calculate_l2_norm, Cipher

class Aggregator:
    def __init__(self):
        self.global_model = SimpleModel()
        self.encryption_keys = {} # Stores {client_id: encryption_key_string}

    def register_client_key(self, client_id, key_string):
        self.encryption_keys[client_id] = key_string

    def verify_proofs(self, submitted_updates):
        verified_updates = []
        for update in submitted_updates:
            client_id = update["client_id"]
            ciphertext = update["ciphertext"]
            proof = update["proof"]
            data_size = update["data_size"]

            # Decrypt to verify hash and L2 norm
            if client_id not in self.encryption_keys:
                print(f"Error: No encryption key for client {client_id}. Skipping verification.")
                continue
            
            cipher = Cipher.from_key_string(self.encryption_keys[client_id])
            decrypted_bytes = cipher.decrypt(ciphertext)
            
            # Reconstruct tensor for verification
            # This assumes all clients send updates of the same shape as the global model parameters
            # Need to know the shape of the model parameters to reconstruct
            # For now, we'll assume a flat tensor and reconstruct based on global model size
            global_model_params_size = get_model_parameters(self.global_model).numel()
            
            try:
                # Attempt to reconstruct the tensor
                # This is a simplification; in a real system, the shape would be communicated
                decrypted_delta = torch.from_numpy(np.frombuffer(decrypted_bytes, dtype=np.float32))
                if decrypted_delta.numel() != global_model_params_size:
                    print(f"Warning: Decrypted delta size mismatch for client {client_id}. Expected {global_model_params_size}, got {decrypted_delta.numel()}. Skipping verification.")
                    continue
            except Exception as e:
                print(f"Error reconstructing tensor for client {client_id}: {e}. Skipping verification.")
                continue

            # Verify hash
            recalculated_hash = calculate_hash(decrypted_delta)
            if recalculated_hash != proof["hash"]:
                print(f"Proof verification failed for client {client_id}: Hash mismatch.")
                continue

            # Verify L2 norm (optional, but good for integrity)
            recalculated_l2_norm = calculate_l2_norm(decrypted_delta)
            if not np.isclose(recalculated_l2_norm, proof["l2_norm"]):
                print(f"Proof verification failed for client {client_id}: L2 norm mismatch.")
                continue

            verified_updates.append({
                "client_id": client_id,
                "ciphertext": ciphertext,
                "proof_hash": proof["hash"], # Store the verified hash for blockchain
                "decrypted_delta": decrypted_delta, # Store for aggregation
                "data_size": data_size
            })
        return verified_updates

    def secure_sum_and_decrypt(self, verified_updates):
        # In a truly secure sum, this would involve multi-party computation (MPC).
        # For this simulation, we decrypt individually and then sum.
        
        if not verified_updates:
            return None

        # Assuming all deltas have the same shape
        first_delta = verified_updates[0]["decrypted_delta"]
        aggregated_delta = torch.zeros_like(first_delta)

        for update in verified_updates:
            aggregated_delta += update["decrypted_delta"]
            
        return aggregated_delta

    def update_global_model(self, aggregated_delta, client_data_sizes):
        current_global_params = get_model_parameters(self.global_model)

        # Calculate weighted average
        total_data_size = sum(client_data_sizes.values())
        
        if total_data_size == 0:
            print("No data from participants to update global model.")
            return

        # The algorithm states wr = wr-1 + weighted_average(decrypted, {ni})
        # Here, aggregated_delta is the sum of individual deltas.
        # To get the weighted average of deltas, we divide the sum by total_data_size
        # if the deltas were already scaled by ni/N.
        # If deltas are just (wi - wr-1), then the weighted average is sum(ni * delta_i) / sum(ni)
        # For simplicity in this simulation, we assume delta_i is already scaled or we apply the average directly.
        # Let's assume aggregated_delta is the sum of (wi - wr-1) * ni
        # So, wr = wr-1 + aggregated_delta / total_data_size
        
        # However, the algorithm says: wr = wr-1 + weighted average(decrypted, {ni})
        # If decrypted is {delta_i}, then weighted average is sum(ni * delta_i) / sum(ni)
        # My `secure_sum_and_decrypt` returns sum(delta_i).
        # Let's adjust: the `secure_sum_and_decrypt` should return a list of decrypted deltas.
        # Then `update_global_model` calculates the weighted average.

        # Re-thinking the aggregation:
        # The algorithm says: aggregated = secure sum({ciphertexti})
        # decrypted = decrypt(aggregated)
        # wr = wr-1 + weighted average(decrypted, {ni})
        # This implies a homomorphic encryption scheme where sum of ciphertexts can be decrypted to sum of plaintexts.
        # My current `Cipher` class is not homomorphic.
        # For simulation, I will modify `secure_sum_and_decrypt` to return the sum of *decrypted* deltas,
        # and then `update_global_model` will apply the weighted average.

        # Let's assume `aggregated_delta` from `secure_sum_and_decrypt` is actually `sum(delta_i)`.
        # If the algorithm implies `weighted average(decrypted, {ni})` means `sum(ni * delta_i) / sum(ni)`,
        # and `secure_sum` gives `sum(delta_i)`, then we need to adjust.

        # For now, let's assume `aggregated_delta` is the sum of `delta_i`s.
        # And the weighted average is `aggregated_delta / num_participants` if all `ni` are equal.
        # If `ni` are different, we need `sum(ni * delta_i) / sum(ni)`.
        # Since `secure_sum_and_decrypt` currently returns `sum(delta_i)`,
        # and `verify_proofs` stores `decrypted_delta`, I will pass the list of `decrypted_delta`s
        # and their `data_size` to `update_global_model`.

        # Let's refine `secure_sum_and_decrypt` to return individual decrypted deltas and their sizes.
        # This will be handled by `verify_proofs` returning `decrypted_delta` directly.
        # So, `update_global_model` will receive a list of `(decrypted_delta, data_size)` tuples.

        # This means `secure_sum_and_decrypt` is not needed as a separate step if we decrypt in `verify_proofs`.
        # The algorithm implies a homomorphic encryption for "secure sum({ciphertexti})".
        # Since `cryptography.fernet` is not homomorphic, I will simulate the "secure sum" by decrypting
        # each ciphertext individually (which happens in `verify_proofs`) and then summing the plaintexts.

        # So, `verify_proofs` will return a list of `{"decrypted_delta": tensor, "data_size": int}`
        # And `update_global_model` will take this list.

        # Re-adjusting the flow based on non-homomorphic encryption:
        # 1. Hospitals encrypt and submit.
        # 2. Aggregator receives ciphertexts and proofs.
        # 3. Aggregator verifies proofs (by decrypting, hashing, L2 norm check).
        #    During this step, it also decrypts the actual delta_i.
        # 4. Aggregator collects all *decrypted* delta_i and their corresponding data_sizes.
        # 5. Aggregator calculates the weighted average of these decrypted delta_i.
        # 6. Aggregator updates the global model.

        # So, `verify_proofs` will return a list of `(decrypted_delta, data_size)` for verified updates.
        # The `secure_sum_and_decrypt` step will be effectively merged into `verify_proofs` and `update_global_model`.

        # Let's modify `verify_proofs` to return the necessary data for aggregation.
        # The current `verify_proofs` already returns `decrypted_delta` and `data_size`.
        # So, `update_global_model` will take the output of `verify_proofs`.

        # `aggregated_updates` will be a list of `{"decrypted_delta": tensor, "data_size": int}`
        
        if not aggregated_delta: # aggregated_delta is now the list of verified updates
            print("No verified updates to aggregate.")
            return

        sum_weighted_deltas = torch.zeros_like(aggregated_delta[0]["decrypted_delta"])
        total_data_size = 0

        for update in aggregated_delta:
            sum_weighted_deltas += update["decrypted_delta"] * update["data_size"]
            total_data_size += update["data_size"]

        if total_data_size == 0:
            print("Total data size is zero, cannot perform weighted average.")
            return

        weighted_average_delta = sum_weighted_deltas / total_data_size
        
        new_global_params = current_global_params + weighted_average_delta
        set_model_parameters(self.global_model, new_global_params)
        print("Global model updated successfully.")

    def get_global_model_weights(self):
        return self.global_model.state_dict()

    def get_global_model_parameters(self):
        return get_model_parameters(self.global_model)
