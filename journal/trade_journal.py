"""
Trade Journal - Log and track all trades
"""

import logging
import csv
import json
from datetime import datetime
from typing import List, Dict
from pathlib import Path

logger = logging.getLogger(__name__)

class TradeJournal:
    """Log and analyze all trades"""
    
    def __init__(self, journal_file: str = "trades.csv"):
        self.journal_file = Path(journal_file)
        self.trades = []
        
        # Create if not exists
        if not self.journal_file.exists():
            self._create_journal_file()
        
        logger.info(f"TradeJournal initialized: {journal_file}")
    
    def _create_journal_file(self):
        """Create journal CSV file with headers"""
        headers = [
            "date", "entry_time", "exit_time",
            "symbol", "direction", "entry_price", "exit_price",
            "stop_loss", "take_profit",
            "position_size", "profit_loss", "profit_loss_pips",
            "setup_type", "confluence_count", "quality_score",
            "status", "notes"
        ]
        
        with open(self.journal_file, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            writer.writeheader()
    
    def log_trade(self, trade: Dict):
        """Log a new trade"""
        try:
            trade["logged_at"] = datetime.now().isoformat()
            self.trades.append(trade)
            
            # Write to CSV
            with open(self.journal_file, 'a', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=trade.keys())
                writer.writerow(trade)
            
            logger.info(f"Trade logged: {trade.get('symbol')} {trade.get('direction')}")
            
        except Exception as e:
            logger.error(f"Failed to log trade: {str(e)}")
    
    def get_win_rate(self) -> float:
        """Calculate win rate"""
        if not self.trades:
            return 0
        
        wins = sum(1 for t in self.trades if float(t.get("profit_loss", 0)) > 0)
        return (wins / len(self.trades)) * 100
    
    def get_profit_factor(self) -> float:
        """Calculate profit factor"""
        profits = sum(float(t.get("profit_loss", 0)) for t in self.trades if float(t.get("profit_loss", 0)) > 0)
        losses = abs(sum(float(t.get("profit_loss", 0)) for t in self.trades if float(t.get("profit_loss", 0)) < 0))
        
        if losses == 0:
            return float('inf') if profits > 0 else 0
        
        return profits / losses
    
    def get_statistics(self) -> Dict:
        """Get comprehensive trade statistics"""
        if not self.trades:
            return {}
        
        total_trades = len(self.trades)
        total_profit = sum(float(t.get("profit_loss", 0)) for t in self.trades)
        win_rate = self.get_win_rate()
        profit_factor = self.get_profit_factor()
        
        return {
            "total_trades": total_trades,
            "total_profit": total_profit,
            "win_rate": win_rate,
            "profit_factor": profit_factor,
            "avg_profit_per_trade": total_profit / total_trades if total_trades > 0 else 0,
        }
    
    def export_report(self, filename: str = "report.json"):
        """Export trade report"""
        report = {
            "generated_at": datetime.now().isoformat(),
            "statistics": self.get_statistics(),
            "trades": self.trades
        }
        
        with open(filename, 'w') as f:
            json.dump(report, f, indent=2)
        
        logger.info(f"Report exported: {filename}")
