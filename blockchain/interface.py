from blockchain_sim.fake_chain import FakeBlockchain

class BlockchainInterface:
    def __init__(self):
        self.blockchain = FakeBlockchain()

    def deploy_contract(self):
        # In a real scenario, this would deploy a smart contract.
        # For the simulated blockchain, we just initialize it.
        print("Simulating smart contract deployment...")
        self.blockchain = FakeBlockchain(chain_file='fake_chain.json')
        print("Fake blockchain initialized.")

    def record_initial_model_hash(self, model_hash):
        print(f"Recording initial model hash: {model_hash}")
        self.blockchain.record_initial_model_hash(model_hash)

    def announce_start_of_round(self, round_num, previous_model_hash):
        print(f"Blockchain: Announcing start of round {round_num} with hash {previous_model_hash}")
        self.blockchain.announce_start_of_round(round_num, previous_model_hash)

    def record_proof_and_timestamp(self, round_num, participant_id, proof_hash):
        print(f"Blockchain: Recording proof for participant {participant_id} in round {round_num}")
        self.blockchain.record_proof_and_timestamp(round_num, participant_id, proof_hash)

    def record_round_result(self, round_num, new_model_hash, participants):
        print(f"Blockchain: Recording round {round_num} result with new model hash {new_model_hash}")
        self.blockchain.record_round_result(round_num, new_model_hash, participants)

    def get_last_model_hash(self):
        return self.blockchain.get_last_model_hash()

    def get_round_participants(self, round_num):
        return self.blockchain.get_round_participants(round_num)

    def get_round_proofs(self, round_num):
        return self.blockchain.get_round_proofs(round_num)
