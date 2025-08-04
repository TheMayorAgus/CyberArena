#!/usr/bin/env python3
"""
Red Project - Automated Red Team Bot
Main entry point for the offensive AI agent, interacting with Arena
"""

import os
import time
import logging
import requests
import random
from typing import Dict, Any

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class RedBot:
    """Automated Red Team Bot using RL/AutoML"""
    
    def __init__(self):
        self.arena_url = "http://arena:8000"
        self.mlflow_uri = os.getenv('MLFLOW_TRACKING_URI', 'http://mlflow:5000')
        self.attack_types = ['probe', 'auth_test', 'sql_injection', 'xss', 'privilege_escalation']
        self.target_ips = ['192.168.1.1', '192.168.1.2', '192.168.1.3'] # Example targets
        self.source_ip = f"10.0.0.{random.randint(1, 254)}"
        self.episode = 0
        
    def connect_to_arena(self) -> bool:
        """Connect to the arena simulation environment"""
        try:
            response = requests.get(f"{self.arena_url}/health", timeout=5)
            if response.status_code == 200:
                logger.info("Successfully connected to Arena")
                return True
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to connect to Arena: {e}")
        return False
    
    def register_with_arena(self):
        """Register Red Bot with Arena"""
        try:
            response = requests.post(f"{self.arena_url}/api/red/register")
            if response.status_code == 200:
                logger.info("Red Bot registered successfully with Arena.")
            else:
                logger.error(f"Failed to register Red Bot: {response.text}")
        except requests.exceptions.RequestException as e:
            logger.error(f"Error registering Red Bot: {e}")

    def get_environment_state(self) -> Dict[str, Any]:
        """Get current environment state from Arena"""
        try:
            response = requests.get(f"{self.arena_url}/api/red/environment")
            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"Failed to get environment state: {response.text}")
        except requests.exceptions.RequestException as e:
            logger.error(f"Error getting environment state: {e}")
        return {}
    
    def perform_attack(self, attack_type: str, target: str) -> Dict[str, Any]:
        """Perform an attack and send it to Arena"""
        payload = {
            "attack_type": attack_type,
            "target": target,
            "source_ip": self.source_ip
        }
        try:
            response = requests.post(f"{self.arena_url}/api/red/attack", json=payload)
            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"Attack failed: {response.text}")
        except requests.exceptions.RequestException as e:
            logger.error(f"Error performing attack: {e}")
        return {"success": False, "reward": -5, "message": "API error"}
    
    def train_episode(self):
        """Train for one episode"""
        self.episode += 1
        logger.info(f"Starting episode {self.episode}")
        
        # Start simulation in Arena
        try:
            requests.post(f"{self.arena_url}/api/simulation/start")
        except requests.exceptions.RequestException as e:
            logger.error(f"Could not start simulation in Arena: {e}")
            return

        done = False
        total_reward = 0
        attack_count = 0
        max_attacks_per_episode = 5

        while not done and attack_count < max_attacks_per_episode:
            env_state = self.get_environment_state()
            if not env_state.get("simulation_active", False):
                logger.info("Simulation not active in Arena, stopping Red Bot episode.")
                break

            attack_type = random.choice(self.attack_types)
            target_ip = random.choice(self.target_ips)
            
            attack_result = self.perform_attack(attack_type, target_ip)
            total_reward += attack_result.get("reward", 0)
            attack_count += 1
            
            logger.info(f"Attack {attack_type} on {target_ip}: {attack_result.get("result")}, Reward: {attack_result.get("reward")}")
            
            # Simple termination condition for the episode
            if attack_result.get("result") == "blocked":
                logger.info("Attack blocked, ending episode early.")
                done = True
            
            time.sleep(random.uniform(1, 3))  # Simulate delay between attacks
        
        logger.info(f"Episode {self.episode} completed. Total reward: {total_reward}, Attacks: {attack_count}")
        
        # Stop simulation in Arena
        try:
            requests.post(f"{self.arena_url}/api/simulation/stop")
        except requests.exceptions.RequestException as e:
            logger.error(f"Could not stop simulation in Arena: {e}")

    def run(self):
        """Main execution loop"""
        logger.info("Red Bot starting...")
        
        # Wait for arena to be ready and register
        while not self.connect_to_arena():
            logger.info("Waiting for Arena to be ready...")
            time.sleep(5)
        self.register_with_arena()
        
        # Training loop
        max_episodes = int(os.getenv('MAX_EPISODES', 5)) # Reduced for quick testing
        for _ in range(max_episodes):
            self.train_episode()
            time.sleep(5) # Wait before starting next episode
        
        logger.info("Red Bot training completed")

if __name__ == '__main__':
    red_bot = RedBot()
    red_bot.run()

