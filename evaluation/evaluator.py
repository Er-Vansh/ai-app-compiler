import os
import sys
import time
import json
import logging
from typing import List, Dict, Any, Optional

# Adjust path to import from app
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.llm_client import LLMClient
from app.pipeline.intent_extractor import IntentExtractor
from app.pipeline.architect import Architect
from app.pipeline.schema_generator import SchemaGenerator
from app.pipeline.validator import Validator
from app.pipeline.repair_engine import RepairEngine
from app.runtime.db_runtime import DBRuntime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("evaluator")

# Prompt Lists
PRODUCT_PROMPTS = [
    "Build a CRM with login, contacts, dashboard, role-based access, and payments.",
    "Build a School Management application with student enrolment, academic grade books, teacher roles, and attendance logs.",
    "Build an E-Commerce portal with product listings, user checkout carts, inventory status, and order billing logs.",
    "Build a Kanban Task Board with project listings, task states (todo, in_progress, done), and user assignments.",
    "Build a Hotel Booking app with room directories, customer reservations, and guest checkout billing logs.",
    "Build a Fitness Tracker app with exercises, workout logs, trainer assignments, and progress analytics.",
    "Build a Library Catalog system with book inventory, member cards, borrowing history, and due date alerts.",
    "Build a Restaurant POS system with dining table layouts, menu items, table order logs, and receipt billings.",
    "Build a Blogging Platform with articles, tags, comment threads, and admin moderator controls.",
    "Build a Ticket Booking portal with concert listings, seat maps, customer reservations, and ticketing invoice rules."
]

EDGE_CASE_PROMPTS = [
    "Build an app",  # Extremely vague
    "A database app with users and items",  # Incomplete structure
    "Create a billing database where only users who are logged out can view invoices.",  # Conflicting security rule
    "Build a blog where comments can be deleted by anybody but also comments are private to the writer.",  # Conflicting roles
    "Build a school portal but don't include any teachers.",  # Missing core roles
    "E-commerce shop with checkouts, but without products or catalog.",  # Incomplete features
    "Build a task tracker where only admin can view tasks but managers can edit them.",  # Conflicting permissions
    "A CRM where payments don't belong to any user or contact.",  # Incomplete relationships
    "Application that handles user portfolios but SQLite database is disabled.",  # Missing runtime parameter
    "Build a messaging app where messages have no receiver and no sender."  # Deficient entity relationships
]

class Evaluator:
    def __init__(self):
        self.llm_client = LLMClient()
        self.intent_extractor = IntentExtractor(self.llm_client)
        self.architect = Architect(self.llm_client)
        self.schema_generator = SchemaGenerator(self.llm_client)
        self.validator = Validator()
        self.repair_engine = RepairEngine(self.llm_client, self.validator)
        self.db_runtime = DBRuntime("evaluation_runtime.db")

    def run_suite(self, api_key: Optional[str] = None, use_fallback: bool = True) -> Dict[str, Any]:
        results = []
        
        all_prompts = [
            *(("product", p) for p in PRODUCT_PROMPTS),
            *(("edge_case", p) for p in EDGE_CASE_PROMPTS)
        ]
        
        total_runs = len(all_prompts)
        successes = 0
        total_latency = 0.0
        validation_failures_initial = 0
        total_repairs = 0

        logger.info(f"Starting compiler evaluation suite ({total_runs} test prompts)...")

        for idx, (p_type, prompt) in enumerate(all_prompts):
            logger.info(f"Evaluating {p_type} prompt {idx+1}/{total_runs}: '{prompt[:60]}...'")
            start_time = time.time()
            stage_latencies = {}

            run_success = False
            error_message = None
            repairs_run = 0
            validated_valid = False
            db_initialized = False

            try:
                # Stage 1: Intent Extraction
                t0 = time.time()
                intent = self.intent_extractor.extract(prompt, api_key=api_key, use_fallback=use_fallback)
                stage_latencies["intent_extraction"] = time.time() - t0

                # Stage 2: System Design (Architect)
                t0 = time.time()
                arch = self.architect.design(intent, api_key=api_key, use_fallback=use_fallback)
                stage_latencies["architect"] = time.time() - t0

                # Stage 3: Schema Generation
                t0 = time.time()
                schemas = self.schema_generator.generate(arch, api_key=api_key, use_fallback=use_fallback)
                stage_latencies["schema_generation"] = time.time() - t0

                # Stage 4: Validation
                t0 = time.time()
                val_result = self.validator.validate(schemas, arch)
                stage_latencies["validation"] = time.time() - t0

                initial_valid = val_result.valid
                if not initial_valid:
                    validation_failures_initial += 1
                    
                    # Stage 5: Repair Engine
                    t0 = time.time()
                    repaired_schemas = self.repair_engine.repair(
                        schemas=schemas,
                        validation_result=val_result,
                        architecture=arch,
                        api_key=api_key,
                        use_fallback=use_fallback
                    )
                    stage_latencies["repair"] = time.time() - t0
                    repairs_run = 1
                    total_repairs += 1
                    
                    # Recheck validation
                    val_result = self.validator.validate(repaired_schemas, arch)
                    schemas = repaired_schemas

                validated_valid = val_result.valid

                # Stage 6: Database Runtime Execution Proof
                if validated_valid:
                    t0 = time.time()
                    self.db_runtime.init_db(schemas.db)
                    stage_latencies["db_runtime"] = time.time() - t0
                    db_initialized = True
                    run_success = True
                    successes += 1
                else:
                    error_message = "Validation failed after repair attempts."

            except Exception as e:
                logger.error(f"Error during compilation run: {str(e)}")
                error_message = str(e)

            latency = time.time() - start_time
            total_latency += latency

            results.append({
                "index": idx + 1,
                "prompt_type": p_type,
                "prompt": prompt,
                "latency_seconds": latency,
                "stage_latencies": stage_latencies,
                "initial_valid": initial_valid if 'initial_valid' in locals() else False,
                "final_valid": validated_valid,
                "repairs_run": repairs_run,
                "db_initialized": db_initialized,
                "success": run_success,
                "error": error_message
            })

        avg_latency = total_latency / total_runs if total_runs > 0 else 0
        success_rate = (successes / total_runs) * 100 if total_runs > 0 else 0
        val_failure_rate = (validation_failures_initial / total_runs) * 100 if total_runs > 0 else 0

        summary = {
            "total_runs": total_runs,
            "success_rate_percent": success_rate,
            "avg_latency_seconds": avg_latency,
            "initial_validation_failure_rate_percent": val_failure_rate,
            "total_repair_attempts": total_repairs,
            "results": results
        }

        # Write results
        os.makedirs("metrics", exist_ok=True)
        with open("metrics/evaluation_results.json", "w") as f:
            json.dump(summary, f, indent=2)

        # Cleanup evaluation DB if it exists
        if os.path.exists("evaluation_runtime.db"):
            try:
                os.remove("evaluation_runtime.db")
            except Exception:
                pass

        return summary

if __name__ == "__main__":
    evaluator = Evaluator()
    # Check if user passed api key in CLI arguments
    api_key = sys.argv[1] if len(sys.argv) > 1 else None
    
    summary = evaluator.run_suite(api_key=api_key, use_fallback=True)
    
    print("\n" + "="*50)
    print("AI APP COMPILER EVALUATION METRICS")
    print("="*50)
    print(f"Total Prompts Executed:       {summary['total_runs']}")
    print(f"Success Rate:                 {summary['success_rate_percent']:.2f}%")
    print(f"Average Compile Latency:       {summary['avg_latency_seconds']:.2f}s")
    print(f"Initial Validation Failure Rate: {summary['initial_validation_failure_rate_percent']:.2f}%")
    print(f"Total Self-Repair Cycles Run: {summary['total_repair_attempts']}")
    print("="*50)
    print("Detailed logs saved to metrics/evaluation_results.json\n")
