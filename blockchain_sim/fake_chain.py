import json
import os
import datetime

class FakeBlockchain:
    def __init__(self, chain_file='fake_chain.json'):
        self.chain_file = chain_file
        self.chain_state = self._load_chain()

    def _load_chain(self):
        if os.path.exists(self.chain_file):
            with open(self.chain_file, 'r') as f:
                return json.load(f)
        return {
            "initial_model_hash": None,
            "rounds": {}
        }

    def _save_chain(self):
        with open(self.chain_file, 'w') as f:
            json.dump(self.chain_state, f, indent=4)

    def record_initial_model_hash(self, model_hash):
        self.chain_state["initial_model_hash"] = model_hash
        self._save_chain()

    def announce_start_of_round(self, round_num, previous_model_hash):
        self.chain_state["rounds"][str(round_num)] = {
            "start_time": str(datetime.datetime.now()),
            "previous_model_hash": previous_model_hash,
            "proofs": [],
            "final_model_hash": None,
            "participants": []
        }
        self._save_chain()

    def record_proof_and_timestamp(self, round_num, participant_id, proof_hash):
        timestamp = str(datetime.datetime.now())
        if str(round_num) in self.chain_state["rounds"]:
            self.chain_state["rounds"][str(round_num)]["proofs"].append({
                "participant_id": participant_id,
                "proof_hash": proof_hash,
                "timestamp": timestamp
            })
            # For simplicity, we'll add participant_id to participants list here
            if participant_id not in self.chain_state["rounds"][str(round_num)]["participants"]:
                self.chain_state["rounds"][str(round_num)]["participants"].append(participant_id)
        self._save_chain()

    def record_round_result(self, round_num, new_model_hash, participants):
        if str(round_num) in self.chain_state["rounds"]:
            self.chain_state["rounds"][str(round_num)]["final_model_hash"] = new_model_hash
            self.chain_state["rounds"][str(round_num)]["participants"] = participants # Overwrite with final list
        self._save_chain()

    def get_last_model_hash(self):
        if not self.chain_state["rounds"]:
            return self.chain_state["initial_model_hash"]
        last_round = max([int(r) for r in self.chain_state["rounds"].keys()])
        return self.chain_state["rounds"][str(last_round)]["final_model_hash"]

    def get_round_participants(self, round_num):
        return self.chain_state["rounds"].get(str(round_num), {}).get("participants", [])

    def get_round_proofs(self, round_num):
        return self.chain_state["rounds"].get(str(round_num), {}).get("proofs", [])
