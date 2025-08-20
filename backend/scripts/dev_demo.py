#!/usr/bin/env python3
"""
Development demo script for MRM Drill.
Demonstrates the complete flow: upload model card -> simulate -> generate report.
"""
import asyncio
import json
import yaml
import httpx
from pathlib import Path
from typing import Dict, Any
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Default configuration
API_BASE_URL = "http://localhost:8000/api/v1"
SAMPLE_MODEL_CARD = {
    "model_name": "Credit Risk Scorecard v2.1",
    "model_version": "2.1.0",
    "model_type": "credit_risk",
    "owner": "Jane Smith",
    "business_unit": "Consumer Banking",
    "description": "Logistic regression model for consumer credit risk assessment",
    "intended_use": "Automated credit decision support for consumer loans up to $50K",
    "methodology": "Logistic regression with regularization, trained on 2-year historical data",
    "data_sources": [
        "Internal credit bureau data",
        "Customer transaction history",
        "External credit bureau (Experian)",
        "Income verification data"
    ],
    "features": [
        "Credit utilization ratio",
        "Payment history (24 months)",
        "Debt-to-income ratio",
        "Employment tenure",
        "Number of credit inquiries",
        "Account age"
    ],
    "target_variable": "default_indicator_90_days",
    "assumptions": [
        "Historical relationships remain stable",
        "Data quality maintained across time periods",
        "No significant economic regime changes",
        "Customer behavior patterns consistent"
    ],
    "limitations": [
        "Limited to established customer segments",
        "May not perform well during economic stress",
        "Requires quarterly recalibration",
        "Not suitable for thin-file customers"
    ],
    "validation_approach": "Walk-forward validation with 6-month out-of-time testing",
    "performance_metrics": {
        "AUC": 0.742,
        "KS_statistic": 0.385,
        "Gini": 0.484,
        "PSI": 0.12
    },
    "regulatory_requirements": [
        "SR 11-7 Model Risk Management",
        "CECL compliance",
        "Fair Credit Reporting Act",
        "Equal Credit Opportunity Act"
    ],
    "inherent_risk": "medium",
    "residual_risk": "low",
    "documentation_links": [
        "Model Development Document v2.1",
        "Validation Report Q3 2023",
        "Governance Approval Memo"
    ],
    "contact_info": "jane.smith@bank.com"
}


class MRMDrillDemo:
    """Demo client for MRM Drill API."""
    
    def __init__(self, base_url: str = API_BASE_URL):
        self.base_url = base_url
        self.card_id = None
        self.simulation_id = None
        
    async def check_health(self) -> bool:
        """Check if the API is healthy."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{self.base_url}/health")
                if response.status_code == 200:
                    logger.info("✅ API health check passed")
                    return True
                else:
                    logger.error(f"❌ API health check failed: {response.status_code}")
                    return False
        except Exception as e:
            logger.error(f"❌ Cannot connect to API: {e}")
            return False
    
    async def upload_model_card(self, model_card_data: Dict[str, Any]) -> str:
        """Upload a model card and return the card ID."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/ingest/model_card/json",
                    json=model_card_data,
                    timeout=30.0
                )
                
                if response.status_code == 200:
                    result = response.json()
                    card_id = result["card_id"]
                    logger.info(f"✅ Model card uploaded successfully: {card_id}")
                    logger.info(f"   Model: {result['model_name']}")
                    logger.info(f"   Owner: {result['owner']}")
                    return card_id
                else:
                    logger.error(f"❌ Failed to upload model card: {response.status_code}")
                    logger.error(f"   Response: {response.text}")
                    raise Exception(f"Upload failed: {response.status_code}")
                    
        except Exception as e:
            logger.error(f"❌ Error uploading model card: {e}")
            raise
    
    async def run_simulation(self, card_id: str, num_rounds: int = 2) -> str:
        """Run a simulation and return the simulation ID."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/simulate/{card_id}",
                    params={"num_rounds": num_rounds},
                    timeout=120.0  # Longer timeout for simulation
                )
                
                if response.status_code == 200:
                    result = response.json()
                    simulation_id = result["simulation_id"]
                    logger.info(f"✅ Simulation completed: {simulation_id}")
                    logger.info(f"   Overall Score: {result.get('overall_score', 'N/A')}")
                    logger.info(f"   Risk Rating: {result.get('risk_rating', 'N/A')}")
                    logger.info(f"   Messages: {len(result.get('transcript', []))}")
                    return simulation_id
                else:
                    logger.error(f"❌ Simulation failed: {response.status_code}")
                    logger.error(f"   Response: {response.text}")
                    raise Exception(f"Simulation failed: {response.status_code}")
                    
        except Exception as e:
            logger.error(f"❌ Error running simulation: {e}")
            raise
    
    async def get_report(self, card_id: str) -> str:
        """Get the markdown audit report."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/report/{card_id}",
                    params={"format": "markdown"},
                    timeout=30.0
                )
                
                if response.status_code == 200:
                    logger.info("✅ Report generated successfully")
                    return response.text
                else:
                    logger.error(f"❌ Failed to get report: {response.status_code}")
                    logger.error(f"   Response: {response.text}")
                    raise Exception(f"Report generation failed: {response.status_code}")
                    
        except Exception as e:
            logger.error(f"❌ Error getting report: {e}")
            raise
    
    async def print_simulation_transcript(self, card_id: str):
        """Print the simulation transcript in a readable format."""
        try:
            async with httpx.AsyncClient() as client:
                # Get latest simulation for the card
                response = await client.get(f"{self.base_url}/simulate/cards/{card_id}/simulations")
                
                if response.status_code == 200:
                    result = response.json()
                    if result["simulations"]:
                        latest_sim = result["simulations"][-1]  # Get most recent
                        sim_id = latest_sim["simulation_id"]
                        
                        # Get full simulation details
                        response = await client.get(f"{self.base_url}/simulate/results/{sim_id}")
                        if response.status_code == 200:
                            sim_data = response.json()["simulation_result"]
                            
                            print("\n" + "="*80)
                            print("🎭 SIMULATION TRANSCRIPT")
                            print("="*80)
                            
                            for i, msg in enumerate(sim_data["transcript"], 1):
                                role_emoji = {
                                    "mrm_validator": "🔍",
                                    "model_owner": "👤", 
                                    "auditor": "⚖️"
                                }.get(msg["role"], "🤖")
                                
                                role_name = msg["role"].replace("_", " ").title()
                                print(f"\n{role_emoji} {role_name} (Message {i}):")
                                print("-" * 40)
                                print(msg["content"])
                                
                            print("\n" + "="*80)
                        
        except Exception as e:
            logger.error(f"Error printing transcript: {e}")
    
    async def save_report_to_file(self, report_content: str, filename: str = None):
        """Save the report to a markdown file."""
        if not filename:
            filename = f"mrm_audit_report_{self.card_id[:8]}.md"
        
        try:
            Path(filename).write_text(report_content, encoding='utf-8')
            logger.info(f"📄 Report saved to: {filename}")
        except Exception as e:
            logger.error(f"❌ Error saving report: {e}")
    
    async def run_full_demo(self, model_card_data: Dict[str, Any] = None):
        """Run the complete demo flow."""
        if model_card_data is None:
            model_card_data = SAMPLE_MODEL_CARD
        
        print("\n🚀 Starting MRM Drill Demo")
        print("=" * 50)
        
        # Step 1: Health check
        print("\n1️⃣ Checking API health...")
        if not await self.check_health():
            print("❌ Cannot proceed - API is not healthy")
            return
        
        # Step 2: Upload model card
        print("\n2️⃣ Uploading model card...")
        self.card_id = await self.upload_model_card(model_card_data)
        
        # Step 3: Run simulation
        print("\n3️⃣ Running MRM simulation...")
        self.simulation_id = await self.run_simulation(self.card_id, num_rounds=2)
        
        # Step 4: Print transcript
        print("\n4️⃣ Displaying simulation transcript...")
        await self.print_simulation_transcript(self.card_id)
        
        # Step 5: Generate report
        print("\n5️⃣ Generating audit report...")
        report_content = await self.get_report(self.card_id)
        
        # Step 6: Save and display report
        print("\n6️⃣ Saving report...")
        await self.save_report_to_file(report_content)
        
        # Print first part of report
        print("\n📋 AUDIT REPORT PREVIEW:")
        print("=" * 50)
        report_lines = report_content.split('\n')
        preview_lines = report_lines[:30]  # First 30 lines
        print('\n'.join(preview_lines))
        if len(report_lines) > 30:
            print(f"\n... ({len(report_lines) - 30} more lines)")
        
        print("\n✅ Demo completed successfully!")
        print(f"   Card ID: {self.card_id}")
        print(f"   Simulation ID: {self.simulation_id}")
        print("   Full report saved to file.")


async def main():
    """Main demo function."""
    demo = MRMDrillDemo()
    
    try:
        await demo.run_full_demo()
    except KeyboardInterrupt:
        print("\n🛑 Demo interrupted by user")
    except Exception as e:
        logger.error(f"❌ Demo failed: {e}")
        raise


if __name__ == "__main__":
    print("MRM Drill Development Demo")
    print("Make sure the FastAPI server is running on http://localhost:8000")
    print("Starting demo in 3 seconds...")
    
    import time
    time.sleep(3)
    
    asyncio.run(main())
