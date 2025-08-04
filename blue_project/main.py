#!/usr/bin/env python3
"""
Blue Project - Automated Defense System
Main entry point for the defensive AI agent, interacting with Arena
"""

import os
import time
import logging
import requests
import random
from typing import Dict, Any, List

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class BlueBot:
    """Automated Defense System using AI"""
    
    def __init__(self):
        self.arena_url = "http://arena:8000"
        self.mlflow_uri = os.getenv('MLFLOW_TRACKING_URI', 'http://mlflow:5000')
        self.defensive_actions = ["block_ip", "alert_admin", "log_event", "deploy_honeypot", "patch_weak_point"]
        self.blocked_ips = set()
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
        """Register Blue Bot with Arena"""
        try:
            response = requests.post(f"{self.arena_url}/api/blue/register")
            if response.status_code == 200:
                logger.info("Blue Bot registered successfully with Arena.")
            else:
                logger.error(f"Failed to register Blue Bot: {response.text}")
        except requests.exceptions.RequestException as e:
            logger.error(f"Error registering Blue Bot: {e}")

    def get_events_from_arena(self, limit: int = 10) -> List[Dict]:
        """Get recent events from Arena for analysis"""
        try:
            response = requests.get(f"{self.arena_url}/api/blue/events?limit={limit}")
            if response.status_code == 200:
                return response.json().get("events", [])
            else:
                logger.error(f"Failed to get events from Arena: {response.text}")
        except requests.exceptions.RequestException as e:
            logger.error(f"Error getting events from Arena: {e}")
        return []
    
    def detect_attack(self, events: List[Dict]) -> Dict[str, Any]:
        """Detect potential attacks from events (placeholder for ML model)"""
        for event in events:
            if event.get("type") == "event_probe" and event.get("result") == "success":
                attack_type = event.get("attack_type", "unknown")
                source_ip = event.get("source_ip", "unknown")
                logger.info(f"Detected potential attack: {attack_type} from {source_ip}")
                return {
                    "attack_detected": True,
                    "attack_type": attack_type,
                    "source_ip": source_ip,
                    "confidence": random.uniform(0.7, 0.95) # Simulate confidence
                }
        return {"attack_detected": False}
    
    def send_defensive_action(self, action: str, target: str = None, confidence: float = 0.5) -> Dict[str, Any]:
        """Send defensive action to Arena"""
        payload = {
            "action": action,
            "target": target,
            "confidence": confidence
        }
        try:
            response = requests.post(f"{self.arena_url}/api/blue/defend", json=payload)
            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"Failed to send defensive action: {response.text}")
        except requests.exceptions.RequestException as e:
            logger.error(f"Error sending defensive action: {e}")
        return {"action_applied": "none", "reward": 0}

    def monitor_and_defend(self):
        """Main monitoring and defense loop for one episode"""
        self.episode += 1
        logger.info(f"Starting Blue Bot defense episode {self.episode}")
        
        # Ensure simulation is active in Arena
        try:
            requests.post(f"{self.arena_url}/api/simulation/start")
        except requests.exceptions.RequestException as e:
            logger.error(f"Could not start simulation in Arena: {e}")
            return

        total_reward = 0
        monitoring_duration = 20 # seconds to monitor events
        start_time = time.time()
        
        while time.time() - start_time < monitoring_duration:
            events = self.get_events_from_arena(limit=5)
            detection = self.detect_attack(events)
            
            if detection.get("attack_detected", False):
                attack_type = detection["attack_type"]
                source_ip = detection["source_ip"]
                confidence = detection["confidence"]

                action_to_take = "log_event" # Default action
                target_for_action = None

                if confidence > 0.8 and source_ip not in self.blocked_ips:
                    action_to_take = "block_ip"
                    target_for_action = source_ip
                    self.blocked_ips.add(source_ip)
                elif confidence > 0.6 and attack_type == "probe":
                    action_to_take = "deploy_honeypot"
                    target_for_action = f"honeypot_{source_ip}"
                elif confidence > 0.7 and "weak_point" in attack_type:
                    action_to_take = "patch_weak_point"
                else:
                    action_to_take = "alert_admin"

                result = self.send_defensive_action(action_to_take, target_for_action, confidence)
                total_reward += result.get("reward", 0)
                logger.info(f"Blue Bot took action: {action_to_take} against {source_ip}. Reward: {result.get('reward')}")
            
            time.sleep(random.uniform(1, 2)) # Check for events every 1-2 seconds
        
        logger.info(f"Defense episode {self.episode} completed. Total reward: {total_reward}")
        
        # Stop simulation in Arena
        try:
            requests.post(f"{self.arena_url}/api/simulation/stop")
        except requests.exceptions.RequestException as e:
            logger.error(f"Could not stop simulation in Arena: {e}")

    def run(self):
        """Main execution loop"""
        logger.info("Blue Bot starting...")
        
        # Wait for arena to be ready and register
        while not self.connect_to_arena():
            logger.info("Waiting for Arena to be ready...")
            time.sleep(5)
        self.register_with_arena()
        
        # Defense monitoring loop
        max_episodes = int(os.getenv('MAX_EPISODES', 5)) # Reduced for quick testing
        for _ in range(max_episodes):
            self.monitor_and_defend()
            time.sleep(5) # Wait before starting next episode
        
        logger.info("Blue Bot defense monitoring completed")
        logger.info(f"Total IPs blocked by Blue Bot: {len(self.blocked_ips)}")

if __name__ == '__main__':
    blue_bot = BlueBot()
    blue_bot.run()

