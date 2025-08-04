#!/usr/bin/env python3
"""
Arena Project - Cybersecurity AI Simulation Environment
Main entry point for the simulation environment with Red/Blue Bot interaction
"""

import os
import time
import logging
import threading
from datetime import datetime
from collections import deque
from flask import Flask, request, jsonify
from flask_cors import CORS

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# Global simulation state
class SimulationState:
    def __init__(self):
        self.active = False
        self.events = deque(maxlen=1000)  # Store last 1000 events
        self.blocked_ips = set()
        self.honeypots = set()
        self.network_state = {
            'services': ['ssh', 'http', 'ftp', 'mysql'],
            'vulnerabilities': ['weak_passwords', 'unpatched_services', 'open_ports'],
            'security_level': 0.5  # 0.0 = very vulnerable, 1.0 = very secure
        }
        self.metrics = {
            'attacks_attempted': 0,
            'attacks_successful': 0,
            'attacks_blocked': 0,
            'false_positives': 0,
            'detection_time_avg': 0.0
        }
        self.red_bot_status = "idle"
        self.blue_bot_status = "idle"
        self.episode = 0
        self.lock = threading.Lock()

    def add_event(self, event):
        with self.lock:
            event['timestamp'] = datetime.now().isoformat()
            event['id'] = len(self.events) + 1
            self.events.append(event)
            logger.info(f"Event added: {event}")

    def get_recent_events(self, limit=10):
        with self.lock:
            return list(self.events)[-limit:]

    def apply_defense_action(self, action, target=None):
        with self.lock:
            if action == 'block_ip' and target:
                self.blocked_ips.add(target)
                self.network_state['security_level'] = min(1.0, self.network_state['security_level'] + 0.1)
                logger.info(f"IP {target} blocked. Security level: {self.network_state['security_level']}")
            elif action == 'deploy_honeypot' and target:
                self.honeypots.add(target)
                logger.info(f"Honeypot deployed at {target}")
            elif action == 'patch_vulnerability':
                if self.network_state['vulnerabilities']:
                    vuln = self.network_state['vulnerabilities'].pop(0)
                    self.network_state['security_level'] = min(1.0, self.network_state['security_level'] + 0.2)
                    logger.info(f"Vulnerability {vuln} patched. Security level: {self.network_state['security_level']}")

    def is_ip_blocked(self, ip):
        with self.lock:
            return ip in self.blocked_ips

    def get_attack_success_probability(self, attack_type):
        """Calculate attack success probability based on current security state"""
        base_prob = {
            'scan': 0.9,
            'brute_force': 0.3,
            'sql_injection': 0.4,
            'xss': 0.5,
            'privilege_escalation': 0.2
        }
        
        security_factor = 1.0 - self.network_state['security_level']
        return base_prob.get(attack_type, 0.3) * security_factor

# Global simulation state instance
sim_state = SimulationState()

@app.route('/')
def index():
    """Main dashboard for the simulation environment"""
    return jsonify({
        "message": "Cybersecurity AI Simulation Environment",
        "status": "running",
        "simulation_active": sim_state.active,
        "services": {
            "arena": "active",
            "mlflow_uri": os.getenv('MLFLOW_TRACKING_URI', 'http://mlflow:5000'),
            "database": "connected"
        }
    })

@app.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({"status": "healthy", "service": "arena"})

@app.route('/api/simulation/status')
def simulation_status():
    """Get current simulation status"""
    return jsonify({
        "simulation_active": sim_state.active,
        "red_bot_status": sim_state.red_bot_status,
        "blue_bot_status": sim_state.blue_bot_status,
        "episode": sim_state.episode,
        "network_state": sim_state.network_state,
        "blocked_ips": list(sim_state.blocked_ips),
        "honeypots": list(sim_state.honeypots),
        "metrics": sim_state.metrics,
        "recent_events": sim_state.get_recent_events(5)
    })

@app.route('/api/simulation/start', methods=['POST'])
def start_simulation():
    """Start a new simulation"""
    sim_state.active = True
    sim_state.episode += 1
    logger.info(f"Starting simulation episode {sim_state.episode}")
    return jsonify({
        "message": "Simulation started", 
        "episode": sim_state.episode,
        "simulation_id": f"sim_{sim_state.episode:03d}"
    })

@app.route('/api/simulation/stop', methods=['POST'])
def stop_simulation():
    """Stop current simulation"""
    sim_state.active = False
    logger.info("Stopping simulation...")
    return jsonify({"message": "Simulation stopped"})

# Red Bot API endpoints
@app.route('/api/red/register', methods=['POST'])
def red_bot_register():
    """Register Red Bot with the simulation"""
    sim_state.red_bot_status = "active"
    logger.info("Red Bot registered")
    return jsonify({"status": "registered", "bot_id": "red_bot_001"})

@app.route('/api/red/attack', methods=['POST'])
def red_bot_attack():
    """Red Bot performs an attack"""
    data = request.get_json()
    attack_type = data.get('attack_type', 'unknown')
    target = data.get('target', 'unknown')
    source_ip = data.get('source_ip', '192.168.1.100')
    
    # Check if IP is blocked
    if sim_state.is_ip_blocked(source_ip):
        sim_state.add_event({
            'type': 'attack_blocked',
            'attack_type': attack_type,
            'source_ip': source_ip,
            'target': target,
            'result': 'blocked',
            'agent': 'red_bot'
        })
        sim_state.metrics['attacks_blocked'] += 1
        return jsonify({
            "success": False,
            "result": "blocked",
            "reward": -10,
            "message": f"Attack blocked - IP {source_ip} is blacklisted"
        })
    
    # Calculate success probability
    success_prob = sim_state.get_attack_success_probability(attack_type)
    import random
    success = random.random() < success_prob
    
    # Record attack event
    sim_state.add_event({
        'type': 'attack_attempt',
        'attack_type': attack_type,
        'source_ip': source_ip,
        'target': target,
        'result': 'success' if success else 'failed',
        'agent': 'red_bot'
    })
    
    # Update metrics
    sim_state.metrics['attacks_attempted'] += 1
    if success:
        sim_state.metrics['attacks_successful'] += 1
        reward = 10
    else:
        reward = -1
    
    logger.info(f"Red Bot attack: {attack_type} -> {target} = {'SUCCESS' if success else 'FAILED'}")
    
    return jsonify({
        "success": success,
        "result": "success" if success else "failed",
        "reward": reward,
        "network_state": sim_state.network_state,
        "message": f"Attack {attack_type} {'succeeded' if success else 'failed'}"
    })

@app.route('/api/red/environment', methods=['GET'])
def red_bot_environment():
    """Get current environment state for Red Bot"""
    return jsonify({
        "network_state": sim_state.network_state,
        "blocked_ips": list(sim_state.blocked_ips),
        "honeypots": list(sim_state.honeypots),
        "simulation_active": sim_state.active
    })

# Blue Bot API endpoints
@app.route('/api/blue/register', methods=['POST'])
def blue_bot_register():
    """Register Blue Bot with the simulation"""
    sim_state.blue_bot_status = "active"
    logger.info("Blue Bot registered")
    return jsonify({"status": "registered", "bot_id": "blue_bot_001"})

@app.route('/api/blue/events', methods=['GET'])
def blue_bot_events():
    """Get recent events for Blue Bot to analyze"""
    limit = request.args.get('limit', 10, type=int)
    events = sim_state.get_recent_events(limit)
    return jsonify({
        "events": events,
        "total_events": len(sim_state.events)
    })

@app.route('/api/blue/defend', methods=['POST'])
def blue_bot_defend():
    """Blue Bot takes a defensive action"""
    data = request.get_json()
    action = data.get('action', 'wait')
    target = data.get('target')
    confidence = data.get('confidence', 0.5)
    
    # Record defense event
    sim_state.add_event({
        'type': 'defense_action',
        'action': action,
        'target': target,
        'confidence': confidence,
        'agent': 'blue_bot'
    })
    
    # Apply defense action
    reward = 0
    if action == 'block_ip' and target:
        sim_state.apply_defense_action('block_ip', target)
        reward = 10 if confidence > 0.7 else 5
    elif action == 'deploy_honeypot' and target:
        sim_state.apply_defense_action('deploy_honeypot', target)
        reward = 5
    elif action == 'patch_vulnerability':
        sim_state.apply_defense_action('patch_vulnerability')
        reward = 15
    elif action == 'alert_admin':
        reward = 2
    elif action == 'log_event':
        reward = 1
    
    logger.info(f"Blue Bot defense: {action} -> {target} (confidence: {confidence})")
    
    return jsonify({
        "action_applied": action,
        "target": target,
        "reward": reward,
        "network_state": sim_state.network_state,
        "message": f"Defense action {action} applied"
    })

# Metrics and monitoring endpoints
@app.route('/api/metrics')
def get_metrics():
    """Get simulation metrics"""
    return jsonify({
        "metrics": sim_state.metrics,
        "network_state": sim_state.network_state,
        "active_defenses": {
            "blocked_ips": len(sim_state.blocked_ips),
            "honeypots": len(sim_state.honeypots)
        }
    })

@app.route('/api/events')
def get_events():
    """Get all events"""
    limit = request.args.get('limit', 50, type=int)
    events = sim_state.get_recent_events(limit)
    return jsonify({
        "events": events,
        "total_events": len(sim_state.events)
    })

if __name__ == '__main__':
    port = int(os.getenv('PORT', 8000))
    debug = os.getenv('FLASK_DEBUG', '0') == '1'
    
    logger.info(f"Starting Arena service on port {port}")
    logger.info(f"MLflow URI: {os.getenv('MLFLOW_TRACKING_URI', 'Not set')}")
    
    app.run(host='0.0.0.0', port=port, debug=debug)

