import torch
import os
import json
import sys
sys.path.append(os.path.abspath('.'))
import torchvision
import torchvision.transforms as transforms
from models.model import SimpleModel, get_model_parameters, set_model_parameters, get_model_weights, evaluate_model
from blockchain.interface import BlockchainInterface
from hospitals.client import HospitalClient
from aggregator.aggregator import Aggregator
from hospitals.utils import calculate_hash
import threading
import time
from torch.utils.data import DataLoader

def run_federated_learning(num_hospitals, hospital_data_splits, rounds, local_epochs):
    # 1. Initialize Global Model
    global_model = SimpleModel()
    initial_global_weights = global_model.state_dict()
    initial_global_params = get_model_parameters(global_model)

    # Load MNIST test dataset for evaluation
    transform = transforms.Compose([
        transforms.ToTensor(),
        transforms.Normalize((0.1307,), (0.3081,))
    ])
    test_dataset = torchvision.datasets.MNIST('./data', train=False, download=True, transform=transform)
    test_loader = DataLoader(test_dataset, batch_size=1000, shuffle=False)

    # 2. Deploy Smart Contract (Simulated)
    blockchain_interface = BlockchainInterface()
    blockchain_interface.deploy_contract()

    # 3. Record hash(w0) on chain
    initial_model_hash = calculate_hash(initial_global_params)
    blockchain_interface.record_initial_model_hash(initial_model_hash)
    print(f"Initial global model hash recorded: {initial_model_hash}")

    aggregator = Aggregator()
    hospital_clients = []
    encryption_keys = {} # To store keys for the aggregator to decrypt

    # Initialize hospitals and register their encryption keys with the aggregator
    for i in range(num_hospitals):
        client_id = f"H{i+1}"
        start_idx, end_idx = hospital_data_splits[i]
        client = HospitalClient(client_id, start_idx, end_idx)
        hospital_clients.append(client)
        encryption_keys[client_id] = client.get_encryption_key()
        aggregator.register_client_key(client_id, encryption_keys[client_id])
        print(f"Hospital {client_id} initialized with encryption key, data from index {start_idx} to {end_idx}.")

    current_global_model_weights = initial_global_weights
    current_global_model_hash = initial_model_hash

    # 4. For r = 1 to T:
    for r in range(1, rounds + 1):
        print(f"\n--- Starting Round {r} ---")

        # (a) Blockchain: announce start of round r and hash(wr−1)
        blockchain_interface.announce_start_of_round(r, current_global_model_hash)

        # (b) Parallel at each hospital Hi:
        submitted_updates = []
        client_threads = []

        def client_task(client, global_weights, epochs):
            print(f"Hospital {client.client_id}: Starting local training...")
            delta_i = client.local_train(global_weights, epochs)
            proof_i = client.generate_proof(delta_i)
            ciphertext_i = client.encrypt_update(delta_i)
            
            # Submit to aggregator (simulated by appending to a shared list)
            submitted_updates.append(client.submit_update(ciphertext_i, proof_i))
            
            # Blockchain: record proof-hash and timestamp
            blockchain_interface.record_proof_and_timestamp(r, client.client_id, proof_i["hash"])
            print(f"Hospital {client.client_id}: Submitted update and recorded proof.")

        for client in hospital_clients:
            thread = threading.Thread(target=client_task, args=(client, current_global_model_weights, local_epochs))
            client_threads.append(thread)
            thread.start()

        for thread in client_threads:
            thread.join() # Wait for all clients to finish

        # (c) Aggregator:
        print(f"\nAggregator: Verifying proofs and aggregating updates for Round {r}...")
        verified_updates = aggregator.verify_proofs(submitted_updates)
        
        if not verified_updates:
            print("Aggregator: No verified updates. Skipping global model update for this round.")
            # If no updates, the model remains the same, but we still need to record its hash
            blockchain_interface.record_round_result(r, current_global_model_hash, [])
            continue

        # Extract decrypted deltas and data sizes for weighted average
        decrypted_deltas_with_sizes = [
            {"decrypted_delta": update["decrypted_delta"], "data_size": update["data_size"]}
            for update in verified_updates
        ]
        
        # Update global model
        aggregator.update_global_model(decrypted_deltas_with_sizes, {u["client_id"]: u["data_size"] for u in verified_updates})
        current_global_model_weights = aggregator.get_global_model_weights()
        current_global_model_hash = calculate_hash(aggregator.get_global_model_parameters())
        
        # (d) Blockchain: record hash(wr) and participant list
        final_participants_in_round = [u["client_id"] for u in verified_updates]
        blockchain_interface.record_round_result(r, current_global_model_hash, final_participants_in_round)
        print(f"Aggregator: Global model updated. New hash recorded: {current_global_model_hash}")

        # Evaluate global model after update
        global_model.load_state_dict(current_global_model_weights)
        test_loss, accuracy = evaluate_model(global_model, test_loader)
        print(f"Round {r} Global Model Test Loss: {test_loss:.4f}, Accuracy: {accuracy:.2f}%")

    # 5. Return wT
    print(f"\n--- Federated Learning Completed after {rounds} rounds ---")
    print(f"Final global model hash: {current_global_model_hash}")
    return aggregator.global_model

if __name__ == "__main__":
    # Clean up previous fake_chain.json if it exists
    if os.path.exists('fake_chain.json'):
        os.remove('fake_chain.json')
        print("Cleaned up previous fake_chain.json")

    # Define dataset split for hospitals (MNIST has 60,000 training samples)
    total_train_samples = 60000
    num_hospitals = 3
    samples_per_hospital = total_train_samples // num_hospitals
    
    hospital_data_splits = []
    for i in range(num_hospitals):
        start_idx = i * samples_per_hospital
        end_idx = (i + 1) * samples_per_hospital if i < num_hospitals - 1 else total_train_samples
        hospital_data_splits.append((start_idx, end_idx))

    final_model = run_federated_learning(num_hospitals=num_hospitals, hospital_data_splits=hospital_data_splits, rounds=3, local_epochs=1)
    print("\nFinal Global Model:")
    print(final_model)

    # Optional: Inspect the fake blockchain state
    with open('fake_chain.json', 'r') as f:
        chain_state = json.load(f)
        print("\n--- Fake Blockchain State ---")
        print(json.dumps(chain_state, indent=4))
