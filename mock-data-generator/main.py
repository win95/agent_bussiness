# mock-data-generator/main.py
"""
Main CLI interface for Hotel AI Mock Data Generator
Provides comprehensive command-line interface for data generation, refresh, export, and API serving
"""

import asyncio
import argparse
import sys
import json
import random
import time
from pathlib import Path

# Import all generators
from generators.base_generator import GenerationConfig, Neo4jConfig
from generators.hotel_generator import HotelGenerator
from neo4j_integration.neo4j_connection_manager import Neo4jConnectionManager

# Import CLI tools
from utils.cli_tools import CLIFormatter

# Import virtualization components
from virtualization import (
    HotelAIVirtualizationEngine, get_virtualization_engine,
    create_virtual_environment, run_scalability_tests, generate_virtualization_report
)

class MockDataGeneratorCLI:
    """Command-line interface for mock data generator"""
    
    def __init__(self):
        self.parser = None
        self.config = None
        self.neo4j_manager = None
        self.formatter = CLIFormatter()
        self.random = random.Random()
        self.version = "1.0.0"
    
    def setup_parser(self):
        """Setup comprehensive argument parser"""
        self.parser = argparse.ArgumentParser(
            description="Hotel AI Mock Data Generator v{}".format(self.version),
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog="""
Hotel AI Mock Data Generator v{self.version}
Comprehensive tool for generating realistic hotel operations data
for testing, demonstration, and development purposes.

Examples:
  %(prog)s generate-static --config config/generator_config.yaml --neo4j
  %(prog)s refresh --backup-path ./backups --neo4j
  %(prog)s export --format neo4j --destination ./exports
  %(prog)s serve --neo4j-backend --port 8001
  %(prog)s validate --schema --workflows --neo4j
  %(prog)s virtualize --agents 20 --guests 50 --duration 60 --time-acceleration 5.0
  %(prog)s stress-test --concurrent-users 100 --duration 10 --output results.json
  %(prog)s scenario create --name "Peak Demand" --type peak_demand
  %(prog)s scenario run --id scenario_12345
  %(prog)s metrics dashboard
  %(prog)s metrics report --period 24h --output metrics.json

For detailed help on any command:
  %(prog)s <command> --help
"""
        )
        
        # Main commands
        subparsers = self.parser.add_subparsers(dest='command', help='Available commands')
        
        # Generate command
        generate_parser = subparsers.add_parser('generate-static', help='Generate complete static dataset')
        generate_parser.add_argument('--config', required=True, help='Configuration file path')
        generate_parser.add_argument('--neo4j', action='store_true', help='Persist to Neo4j')
        generate_parser.add_argument('--seed', type=int, help='Random seed for reproducibility')
        generate_parser.add_argument('--scale', choices=['small', 'medium', 'large', 'custom'], default='small', help='Data scale preset')
        generate_parser.add_argument('--validate-workflows', action='store_true', help='Validate workflow compatibility')
        generate_parser.add_argument('--export-after', help='Export data after generation', action='store_true')
        
        # Refresh command
        refresh_parser = subparsers.add_parser('refresh', help='Refresh existing data')
        refresh_parser.add_argument('--backup-path', required=True, help='Backup directory path')
        refresh_parser.add_argument('--neo4j', action='store_true', help='Refresh Neo4j data')
        refresh_parser.add_argument('--clear-existing', action='store_true', help='Clear existing mock data before refresh')
        refresh_parser.add_argument('--config', help='Configuration file path')
        
        # Export command
        export_parser = subparsers.add_parser('export', help='Export generated data')
        export_parser.add_argument('--format', choices=['neo4j', 'json', 'csv', 'yaml'], required=True, help='Export format')
        export_parser.add_argument('--destination', required=True, help='Export destination path')
        export_parser.add_argument('--include-relationships', action='store_true', help='Include relationships in export')
        export_parser.add_argument('--include-workflows', action='store_true', help='Include workflow test data')
        export_parser.add_argument('--backup-compressed', action='store_true', help='Create compressed backup')
        
        # Serve command
        serve_parser = subparsers.add_parser('serve', help='Start mock API server')
        serve_parser.add_argument('--neo4j-backend', action='store_true', help='Use Neo4j as backend')
        serve_parser.add_argument('--port', type=int, default=8001, help='Server port')
        serve_parser.add_argument('--static-data', action='store_true', help='Use static generated data')
        serve_parser.add_argument('--auto-reload', action='store_true', help='Auto-reload on file changes')
        
        # Validate command
        validate_parser = subparsers.add_parser('validate', help='Validate generated data')
        validate_parser.add_argument('--schema', action='store_true', help='Validate schema compliance')
        validate_parser.add_argument('--workflows', action='store_true', help='Validate workflow compatibility')
        validate_parser.add_argument('--neo4j', action='store_true', help='Validate Neo4j data integrity')
        validate_parser.add_argument('--detailed-report', action='store_true', help='Generate detailed validation report')
        validate_parser.add_argument('--performance', action='self.store_true', help='Run performance benchmarks')
        
        # Test command
        test_parser = subparsers.add_parser('test-workflows', help='Run workflow test scenarios')
        test_parser.add_argument('--scenarios', help='Comma-separated list of scenario categories')
        test_parser.add_argument('--neo4j', action='store_true', help='Run tests against Neo4j data')
        test_parser.add_argument('--parallel', action='store_true', help='Run tests in parallel')
        test_parser.add_argument('--output-format', choices=['json', 'junit', 'html'], default='json', help='Test output format')
        test_parser.add_argument('--verbose', action='store_true', help='Verbose test output')
        
        # Virtualization commands
        virtualize_parser = subparsers.add_parser('virtualize', help='Start virtualization environment')
        virtualize_parser.add_argument('--config', help='Virtualization configuration file')
        virtualize_parser.add_argument('--agents', type=int, default=20, help='Number of virtual agents')
        virtualize_parser.add_argument('--guests', type=int, default=50, help='Number of virtual guests')
        virtualize_parser.add_argument('--duration', type=int, default=60, help='Simulation duration in minutes')
        virtualize_parser.add_argument('--time-acceleration', type=float, default=1.0, help='Time acceleration factor')
        virtualize_parser.add_argument('--enable-coordination', action='store_true', help='Enable agent coordination')
        virtualize_parser.add_argument('--record', action='store_true', help='Record simulation for replay')
        
        # Scalability testing command
        stress_parser = subparsers.add_parser('stress-test', help='Run scalability stress tests')
        stress_parser.add_argument('--concurrent-users', type=int, default=100, help='Concurrent users to simulate')
        stress_parser.add_argument('--coordination-tasks', type=int, default=50, help='Agent coordination tasks')
        stress_parser.add_argument('--duration', type=int, default=10, help='Test duration in minutes')
        stress_parser.add_argument('--pattern', choices=['constant', 'ramp', 'spike'], default='ramp', help='Load pattern')
        stress_parser.add_argument('--output', help='Output file for test results')
        
        # Scenario management command
        scenario_parser = subparsers.add_parser('scenario', help='Manage simulation scenarios')
        scenario_parser.add_argument('action', choices=['list', 'create', 'run', 'delete'], help='Scenario action')
        scenario_parser.add_argument('--name', help='Scenario name')
        scenario_parser.add_argument('--description', help='Scenario description')
        scenario_parser.add_argument('--type', choices=['basic_operations', 'peak_demand', 'emergency_response', 'scalability_stress'], help='Scenario type')
        scenario_parser.add_argument('--id', help='Scenario ID for run/delete operations')
        
        # Replay command
        replay_parser = subparsers.add_parser('replay', help='Replay recorded simulation')
        replay_parser.add_argument('--recording-id', help='Recording ID to replay')
        replay_parser.add_argument('--mode', choices=['full_speed', 'variable_speed', 'step_by_step'], default='full_speed', help='Replay mode')
        replay_parser.add_argument('--speed', type=float, default=1.0, help='Replay speed multiplier')
        
        # Metrics command
        metrics_parser = subparsers.add_parser('metrics', help='Virtualization metrics and analytics')
        metrics_parser.add_argument('action', choices=['dashboard', 'report', 'export'], help='Metrics action')
        metrics_parser.add_argument('--format', choices=['json', 'csv'], default='json', help='Export format')
        metrics_parser.add_argument('--period', help='Time period for report (e.g., 1h, 24h, 7d)')
        metrics_parser.add_argument('--output', help='Output file path')
        
        # General options
        self.parser.add_argument('--version', action='version', version='%(prog)s {}'.format(self.version))
        self.parser.add_argument('--verbose', action='store_true', help='Verbose output')
        self.parser.add_argument('--log-level', choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'], default='INFO', help='Log level')
    
    async def execute_command(self, args):
        """Execute specified command"""
        
        # Load configuration
        self.config = self._load_configuration(args)
        
        # Initialize Neo4j manager if needed
        if hasattr(args, 'neo4j') and args.neo4j:
            neo4j_config = Neo4jConfig(
                uri=self.config.get('neo4j', {}).get('uri', 'bolt://localhost:7687'),
                username=self.config.get('neo4j', {}).get('username', 'neo4j'),
                password=self.config.get('neo4j', {}).get('password', 'hotel_mock_password'),
                database=self.config.get('neo4j', {}).get('database', 'neo4j')
            )
            self.neo4j_manager = Neo4jConnectionManager(neo4j_config)
            
            if not await self.neo4j_manager.connect():
                self.formatter.error("Failed to connect to Neo4j")
                return 1
        
        # Execute command
        try:
            if args.command == 'generate-static':
                return await self._handle_generate_static(args)
            elif args.command == 'refresh':
                return await self._handle_refresh(args)
            elif args.command == 'export':
                return await self._handle_export(args)
            elif args.command == 'serve':
                return await self._handle_serve(args)
            elif args.command == 'validate':
                return await self._handle_validate(args)
            elif args.command == 'test-workflows':
                return await self._handle_test_workflows(args)
            elif args.command == 'virtualize':
                return await self._handle_virtualize(args)
            elif args.command == 'stress-test':
                return await self._handle_stress_test(args)
            elif args.command == 'scenario':
                return await self._handle_scenario(args)
            elif args.command == 'replay':
                return await self._handle_replay(args)
            elif args.command == 'metrics':
                return await self._handle_metrics(args)
            elif args.command == 'version':
                self.formatter.success(f"Hotel AI Mock Data Generator v{self.version}")
                return 0
            elif args.command == 'help':
                self.parser.print_help()
                return 0
            else:
                self.formatter.error(f"Unknown command: {args.command}")
                self.parser.print_help()
                return 1
                
        except Exception as e:
            self.formatter.error(f"Command execution failed: {e}")
            return 1
        finally:
            # Cleanup
            if self.neo4j_manager:
                await self.neo4j_manager.close()
    
    async def _handle_generate_static(self, args):
        """Handle static data generation"""
        self.formatter.info("Starting static data generation...")
        
        # Load scale configuration
        scale_config = self._get_scale_config(args.scale)
        
        # Set seed for reproducibility
        if args.seed:
            self.random.seed(args.seed)
            self.formatter.info(f"Using deterministic seed: {args.seed}")
        
        # Create all generators
        hotel_generator = HotelGenerator(self.neo4j_manager)
        
        # Generate complete dataset
        generation_results = {}
        
        # Generate hotel data
        self.formatter.info("🏨 Generating hotel configuration...")
        hotel_data = await hotel_generator.generate_complete_hotel_config(scale_config)
        generation_results["hotel"] = hotel_data
        
        # Validate workflows if requested
        if args.validate_workflows:
            from workflows.workflow_validator import WorkflowValidator
            validator = WorkflowValidator(self.neo4j_manager)
            validation_result = await validator.validate_dataset(hotel_data)
            generation_results["workflow_validation"] = validation_result
        
        # Persist to Neo4j if requested
        if args.neo4j:
            self.formatter.info("💾 Persisting data to Neo4j...")
            from neo4j_integration.bulk_importer import BulkDataImporter
            importer = BulkDataImporter(self.neo4j_manager)
            import_result = await importer.import_complete_dataset(hotel_data)
            generation_results["neo4j_import"] = import_result
        
        # Export after generation if requested
        if args.export_after:
            self.formatter.info("📤 Exporting data...")
            from export.neo4j_exporter import Neo4jExporter
            exporter = Neo4jExporter(self.neo4j_manager)
            export_path = await exporter.export_cypher(
                destination_path="./exports/hotel_mock_data.cypher",
                include_relationships=True
            )
            generation_results["export"] = {"cypher_file": export_path}
        
        # Display results
        self._display_generation_results(generation_results)
        self.formatter.success("Static data generation completed!")
        
        return 0
    
    async def _handle_refresh(self, args):
        """Handle data refresh with backup"""
        self.formatter.info("Starting data refresh with backup...")
        
        # Create backup
        if args.backup_path:
            from export.backup_manager import BackupManager
            backup_manager = BackupManager(self.neo4j_manager)
            backup_path = await backup_manager.create_backup(args.backup_path)
            
            if not backup_path:
                self.formatter.error("Backup creation failed")
                return 1
        
        # Clear existing mock data if requested
        if args.clear_existing:
            self.formatter.info("🧹 Clearing existing mock data...")
            cleared_count = await self.neo4j_manager.clear_existing_mock_data()
            self.formatter.info(f"Cleared {cleared_count} mock data items")
        
        # Load refresh configuration
        refresh_config = self._load_configuration(args)
        
        # Generate fresh data
        self.formatter.info("🔄 Generating fresh dataset...")
        
        # Load scale configuration
        scale_config = refresh_config.get("data_generation", {}).get("scale", "small")
        
        # Create generators
        hotel_generator = HotelGenerator(self.neo4j_manager)
        
        # Generate fresh data
        fresh_data = await hotel_generator.generate_complete_hotel_config(scale_config)
        
        # Import fresh data to Neo4j
        if args.neo4j:
            self.formatter.info("💾 Importing fresh data to Neo4j...")
            from neo4j_integration.bulk_importer import BulkDataImporter
            importer = BulkDataImporter(self.neo4j_manager)
            import_result = await importer.import_complete_dataset(fresh_data)
            
            self.formatter.success(f"Data refresh completed! Backup at: {backup_path}")
            return 0
        
        return 0
    
    async def _handle_export(self, args):
        """Handle data export"""
        self.formatter.info("Exporting data...")
        
        # Create exporter
        from export.neo4j_exporter import Neo4jExporter
        exporter = Neo4jExporter(self.neo4j_manager)
        
        export_path = await exporter.export_cypher(
            destination_path=args.destination,
            include_relationships=args.include_relationships,
            include_workflow_data=args.include_workflows
        )
        
        self.formatter.success(f"Data exported to: {export_path}")
        return 0
    
    async def _handle_serve(self, args):
        """Handle mock API server startup"""
        self.formatter.info(f"Starting mock API server on port {args.port}...")
        
        if args.static_data:
            self.formatter.info("Using static generated data")
        else:
            self.formatter.info("Using Neo4j backend")
        
        # Start server
        from api_mocks.mock_server import MockAPIServer
        
        # Create mock data if using static data
        if args.static_data:
            from data_generator_engine import DataGeneratorEngine
            engine = DataGeneratorEngine(self.config)
            generated_data = await engine.generate_complete_dataset()
            
            mock_server = MockAPIServer(generated_data, port=args.port)
        else:
            mock_server = MockAPIServer(port=args.port, neo4j_manager=self.neo4j_manager)
        
        try:
            await mock_server.start_server()
        except KeyboardInterrupt:
            self.formatter.info("\nServer stopped by user")
        except Exception as e:
            self.formatter.error(f"Server error: {e}")
        
        return 0
    
    async def _handle_validate(self, args):
        """Handle data validation"""
        self.formatter.info("Validating generated data...")
        
        validation_results = {}
        
        # Schema validation
        if args.schema:
            self.formatter.info("🔍 Validating Neo4j schema...")
            schema_validation = await self.neo4j_manager.validate_schema()
            validation_results["schema"] = schema_validation
        
        # Workflow validation
        if args.workflows:
            self.formatter.info("🔧 Validating workflow compatibility...")
            from workflows.workflow_validator import WorkflowValidator
            validator = WorkflowValidator(self.neo4j_manager)
            workflow_validation = await validator.validate_all_categories()
            validation_results["workflows"] = workflow_validation
        
        # Neo4j data validation
        if args.neo4j:
            self.formatter.info("🔧 Validating Neo4j data integrity...")
            integrity_check = await self.neo4j_manager.run_health_check()
            validation_results["neo4j_integrity"] = integrity_check
        
        # Generate detailed report
        report = self._generate_validation_report(validation_results)
        
        # Save report
        report_path = f"validation_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2)
        
        self.formatter.success(f"Validation completed! Report saved to: {report_path}")
        self._display_validation_results(validation_results)
        
        return 0
    
    async def _handle_test_workflows(self, scenarios: str, parallel: bool = False, output_format: str = 'json', verbose: bool = False):
        """Handle workflow testing"""
        self.formatter.info("Running workflow test scenarios...")
        
        from workflows.integration_tester import IntegrationTester
        
        tester = IntegrationTester(self.neo4j_manager)
        
        if scenarios:
            scenario_categories = [s.strip() for s in scenarios.split(',')]
        else:
            scenario_categories = ["staff_management", "guest_processing", "inventory_management", "cross_departmental"]
        
        if parallel:
            test_results = await tester.run_parallel_tests(scenario_categories)
        else:
            test_results = {}
            for category in scenario_categories:
                test_results[category] = await tester.run_category_tests(category)
        
        # Generate test output
        if output_format == 'html':
            await self._generate_html_test_report(test_results, scenario_categories)
        elif output_format == 'junit':
            await self._generate_junit_tests(test_results, scenario_categories)
        else:
            await self._display_test_results(test_results)
        
        self.formatter.success("Workflow testing completed!")
        return 0
    
    def _load_configuration(self, args) -> Dict[str, Any]:
        """Load configuration from file or defaults"""
        config = {
            "data_generation": {
                "scale": {
                    "hotel_count": 1,
                    "room_count": 50,
                    "guest_count": 80,
                    "staff_count": 25,
                    "reservation_count": 60,
                    "mobile_accounts": True,
                    "history_months": 24
                },
                "realism": {
                    "seasonality": True,
                    "behavioral_modeling": True,
                    "mobile_app_patterns": True
                },
                "export": {
                    "neo4j": True,
                    "json": True,
                    "csv": True,
                    "yaml": True,
                    "migration_package": True
                }
            },
            "neo4j": {
                "connection": {
                    "uri": self.config.get("neo4j", {}).get("uri", "bolt://localhost:7687"),
                    "username": self.config.get("neo4j", {}).get("username", "neo4j"),
                    "password": self.config.get("neo4j", {}).get("password", "hotel_mock_password"),
                    "database": self.config.get("neo4j", {}).get("database", "neo4j")
                },
                "optimization": {
                    "batch_size": 100,
                    "create_constraints": True,
                    "create_indexes": True,
                    "max_connection_lifetime": 3600,
                    "max_connection_pool_size": 100
                },
                "isolation": {
                    "mock_namespace": "MOCK_DATA",
                    "boundaries": True
                }
            },
            "mock_api": {
                "server": {
                    "host": "0.0.0.0",
                    "port": 8001,
                    "cors_enabled": True,
                    "request_logging": True
                }
            }
        }
        
        # Override with file config if provided
        if hasattr(args, 'config') and args.config:
            with open(args.config, 'r') as f:
                file_config = json.load(f)
                config.update(file_config)
        
        return config
    
    def _get_scale_config(self, scale: str) -> Dict[str, Any]:
        """Get scale configuration"""
        scale_configs = {
            "small": {
                "hotel_count": 1,
                "room_count": 50,
                "guest_count": 80,
                "staff_count": 25,
                "reservation_count": 60
            },
            "medium": {
                "hotel_count": 2,
                "room_count": 100,
                "guest_count": 160,
                "staff_count": 50,
                "reservation_count": 120
            },
            "large": {
                "hotel_count": 3,
                "room_count": 200,
                "guest_count": 320,
                "staff_count": 100,
                "reservation_count": 240
            },
            "custom": {
                "hotel_count": 1,
                "room_count": 50,
                "guest_count": 80,
                "staff_count": 25,
                "reservation_count": 60
            }
        }
        
        return scale_configs.get(scale, scale_configs["small"])
    
    def _display_generation_results(self, results: Dict[str, Any]):
        """Display generation results"""
        self.formatter.info("\n📊 Generation Results:")
        
        if "hotel" in results:
            hotel = results["hotel"]
            self.formatter.info(f"  🏨 Hotel: {hotel['name']} ({hotel['type']})")
            self.formatter.info(f"  📍 Location: {hotel['location']['city']}, {hotel['location']['state']}")
            self.formatter.info(f"  📞 Rating: {hotel['rating']}/5.0 ({hotel['rating']}/5.0)")
            self.formatter.info(f"  🏛️ Total Rooms: {len(results.get('rooms', []))}")
            self.formatter.info(f"  🛎️ Facilities: {len(results.get('facilities', []))}")
        
        if "neo4j_import" in results:
            import_result = results["neo4j_import"]
            self.formatter.info(f"  💾 Neo4j Import:")
            self.formatter.info(f"    - Hotels: {import_result.get('created', 0)}")
            self.formatter.info(f"    - Rooms: {import_result.get('created', 0)}")
            self.formatter.info(f"    - Facilities: {import_result.get('created', 0)}")
            self.formatter.info(f"    - Time: {import_result.get('total_time', 0):.2f}s")
        
        if "workflow_validation" in results:
            validation = results["workflow_validation"]
            self.formatter.info(f"  🔧 Workflow Validation:")
            self.formatter_info(f"    - Overall: {'✓' if validation['overall_compatibility'] else '❌'}")
            
            for category, result in validation.get("category_results", {}).items():
                status = "✓" if result.get("compatible", False) else "❌"
                self.formatter.info(f"    - {category}: {status}")
        
        if "schema" in results:
            schema_validation = results["schema"]
            self.formatter.info(f"  🔍 Schema Validation:")
            self.formatter.info(f"    - Constraints: {'✓' if schema_validation['constraints'].get("success_count", 0) > 0 else '❌'}")
            self.formatter.info(f"    - Indexes: {'✓' if schema_validation["indexes"].get("success_count", 0) > 0 else '❌'}")
            self.formatter.info(f"    - Health: {'✓' if schema_validation["health"]["healthy"] else '❌'}")
    
        self.formatter.success("\n✅ Static data generation completed!")
    
    def _display_validation_results(self, results: Dict[str, Any]):
        """Display validation results"""
        self.formatter.info("\n🔍 Validation Results:")
        
        if "schema" in results:
            schema = results["schema"]
            self.formatter.info(f"  📊 Schema Health: {'✓' if schema["health"]["healthy"] else '❌'}")
            
            constraints = schema["constraints"]
            self.formatter.info(f"    Constraints: {constraints.get('success_count', 0)} created, {constraints.get('failed_count', 0)} failed")
            
            indexes = schema["indexes"]
            self.formatter.info(f"    Indexes: {indexes.get('success_count', 0)} created, {indexes.get('failed_count', 0)} failed")
            
            health_details = schema["health"]
            if "connection_test" in health_details:
                self.formatter.info(f"  Connection: {'✓' if health_details["connection_test"] else '❌'}")
            if "query_performance" in health_details:
                self.formatter.info(f"  Query Performance: {health_details["query_stats"]["avg_query_time"]:.2f}s avg")
                self.formatter.info(f"  Total Queries: {health_details["query_stats"]["total_queries"]}")
        
        if "neo4j_integrity" in results:
            integrity = results["neo4j_integrity"]
            self.formatter.info(f"  Data Integrity: {'✓' if integrity["healthy"] else '❌'}")
            
            total_nodes = integrity["total_nodes"]
            isolated_nodes = integrity["isolated_nodes"]
            connected_nodes = integrity["connected_nodes"]
            self.formatter.info(f"  Total Nodes: {total_nodes}")
            if isolated_nodes > 0:
                self.formatter.info(f"    ⚠️ Warning: {isolated_nodes} isolated nodes detected")
        
        if "workflows" in results:
            workflows = results["workflows"]
            self.formatter.info(f"  Workflow Compatibility: {'✓' if workflows['overall_compatibility'] else '❌'}")
            
            for category, result in workflows.get("category_results", {}).items():
                status = "✓" if result.get("compatible", False) else "❌"
                self.formatter.info(f"    - {category}: {status}")
        
        self.formatter.success("\n✅ Validation completed!")
    
    def _display_test_results(self, results: Dict[str, Any]):
        """Display test results"""
        self.formatter.info("\n🧪 Test Results:")
        
        for category, category_results in results.items():
            total_tests = category_results.get("total_tests", 0)
            passed = category_results.get("passed", 0)
            failed = category_results.get("failed", 0)
            
            self.formatter.info(f"  📊 {category}: {passed}/{total_tests} tests passed")
            
            if failed > 0:
                self.formatter.info(f"    ❌ Failed Tests: {failed}")
                for failure in category_results.get("details", []):
                    if failure["result"] == "FAILED":
                        self.formatter.info(f"      - {failure['test_id']}: {failure['message']}")
        
        self.formatter.success("\n✅ Workflow testing completed!")
    
    async def _generate_html_test_report(self, results: Dict[str, Any], scenarios: List[str]):
        """Generate HTML test report"""
        report = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Workflow Test Report</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .header {{ background-color: #2c3e50; color: white; padding: 20px; text-align: center; border-radius: 8px; margin-bottom: 20px; }}
                .results {{ margin: 20px; }}
                .test-item {{ padding: 10px; margin: 5px 0; border-left: 3px solid #ddd; border-radius: 4px; }}
                .pass {{ color: #28a745; }}
                .fail {{ color: #dc3545; }}
                .neutral {{ color: #6c757d; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>Hotel AI Workflow Test Report</h1>
                <p>Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
            </div>
            <div class="results">
                """
        
        # Add results for each scenario
        for scenario, category_results in results.items():
            report += f"""
                <h2>{scenario}</h2>
                <table class="test-table">
                    <thead>
                        <tr>
                            <th>Test ID</th>
                            <th>Description</th>
                            <th>Status</th>
                            <th>Execution Time</th>
                            <th>Result</th>
                        </tr>
                    </thead>
                    <tbody>
            """
            
            for test in category_results.get("details", []):
                test_class = "pass" if test["result"] == "PASSED" else "fail" if test["result"] == "FAILED" else "neutral"
                report += f"""
                        <tr class="{test_class}">
                            <td>{test.get("test_id", "N/A")}</td>
                            <td>{test.get("description", "N/A")}</td>
                            <td>{test.get("status", "N/A")}</td>
                            <td>{test.get("execution_time", "N/A")}</td>
                            <td>{test.get("result", "N/A")}</td>
                        </tr>
                """
            
            report += """
                    </tbody>
                </table>
            </div>
        """
        
        report += """
            </body>
        </html>
        """
        
        return report
    
    async def _generate_junit_tests(self, results: Dict[str, Any], scenarios: List[str]):
        """Generate JUnit test suite"""
        report = f"""
        import pytest
        
        # Generate JUnit tests dynamically
        for category, category_results in results.items():
            for test in category_results.get("tests", []):
                test_method = f"test_{category}_{test['test_id']}"
                test_code = f"""
@pytest.mark.asyncio
async def {test_method}():
                    # Test implementation would go here
                    assert {test.get("expected_result", False) == test.get("actual_result", False)
                """
                
                report += test_code + "\n"
        
        report += f"""
# Generated by Hotel AI Mock Data Generator
# Run with: pytest -v
        """
        
        # Save JUnit file
        test_filename = f"test_workflows_{datetime.now().strftime('%Y%m%d_%H%M%S')}.py"
        with open(test_filename, 'w') as f:
            f.write(report)
        
        return test_filename
    
    async def _display_test_results(self, results: Dict[str, Any]):
        """Display test results"""
        self.formatter.info("\n🧪 Test Results:")
        
        total_tests = 0
        total_passed = 0
        total_failed = 0
        
        for category, category_results in results.items():
            tests = category_results.get("tests", [])
            passed = len([t for t in tests if t.get("result") == "PASSED"])
            failed = len([t for t in tests if t.get("result") == "FAILED"])
            
            total_tests += len(tests)
            total_passed += passed
            total_failed += failed
            
            self.formatter.info(f"  📊 {category}: {passed}/{total_tests} tests passed")
            
            if failed > 0:
                self.formatter.info(f"    ❌ Failed Tests: {failed}")
                for failure in category_results.get("details", []):
                    if failure.get("result") == "FAILED":
                        self.formatter.info(f"      - {failure.get("test_id", "N/A")}: {failure.get("message", "Unknown error")}")
        
        overall_success = total_failed == 0 and total_tests > 0
        
        self.formatter.info(f"\n📊 Overall: {total_passed}/{total_tests} tests passed")
        
        if overall_success:
            self.formatter.success("✅ All tests passed!")
        else:
            self.formatter.warning(f"⚠ Some tests failed - check details above")
        
        return overall_success
    
    async def _handle_virtualize(self, args):
        """Handle virtualization command"""
        try:
            self.formatter.info("Starting hotel virtualization...")
            
            # Get virtualization engine
            engine = get_virtualization_engine()
            
            # Initialize if needed
            if not engine.is_initialized:
                from virtualization import VirtualizationConfig, IntegrationConfig
                virt_config = VirtualizationConfig()
                integration_config = IntegrationConfig()
                await engine.initialize(virt_config, integration_config)
            
            # Start virtual environment
            env_config = {
                "agent_count": args.agents,
                "guest_count": args.guests,
                "enable_coordination": args.enable_coordination,
                "time_acceleration": args.time_acceleration
            }
            
            env_id = await engine.start_virtual_environment(env_config)
            
            self.formatter.success(f"Virtual environment started: {env_id}")
            self.formatter.info(f"Agents: {args.agents}, Guests: {args.guests}")
            self.formatter.info(f"Duration: {args.duration} minutes, Time acceleration: {args.time_acceleration}x")
            
            # Keep running for specified duration
            await asyncio.sleep(args.duration * 60)
            
            return 0
            
        except Exception as e:
            self.formatter.error(f"Virtualization failed: {e}")
            return 1
    
    async def _handle_stress_test(self, args):
        """Handle stress testing command"""
        try:
            self.formatter.info("Starting scalability stress tests...")
            
            test_config = {
                "concurrent_users": args.concurrent_users,
                "coordination_tasks": args.coordination_tasks,
                "enabled_tests": ["concurrent_users", "agent_coordination", "peak_demand"]
            }
            
            results = await run_scalability_tests(test_config)
            
            # Display results
            self.formatter.info("Stress test results:")
            for test_result in results["test_results"]:
                scenario = test_result["scenario"]
                result = test_result["result"]
                status = "✓" if result.success else "❌"
                self.formatter.info(f"  {status} {scenario}: {result.summary.get('overall_performance_score', 0):.2f}")
            
            # Save results if output file specified
            if args.output:
                import json
                with open(args.output, 'w') as f:
                    json.dump(results, f, indent=2, default=str)
                self.formatter.success(f"Results saved to: {args.output}")
            
            return 0
            
        except Exception as e:
            self.formatter.error(f"Stress test failed: {e}")
            return 1
    
    async def _handle_scenario(self, args):
        """Handle scenario management command"""
        try:
            from virtualization import VirtualizationConfig
            engine = get_virtualization_engine()
            
            if not engine.is_initialized:
                await engine.initialize()
            
            dashboard = engine.dashboard
            
            if args.action == "list":
                scenarios = list(dashboard.scenarios.values())
                self.formatter.info(f"Available scenarios ({len(scenarios)}):")
                for scenario in scenarios:
                    self.formatter.info(f"  {scenario.id}: {scenario.name} ({scenario.scenario_type.value})")
                    
            elif args.action == "create":
                if not args.name or not args.type:
                    self.formatter.error("--name and --type required for create")
                    return 1
                
                scenario_data = {
                    "name": args.name,
                    "description": args.description or f"Scenario {args.name}",
                    "scenario_type": args.type,
                    "scale": "medium",
                    "complexity": "intermediate",
                    "duration_hours": 2
                }
                
                scenario_id = await dashboard.create_scenario(scenario_data)
                self.formatter.success(f"Scenario created: {scenario_id}")
                
            elif args.action == "run":
                if not args.id:
                    self.formatter.error("--id required for run")
                    return 1
                
                execution_id = await dashboard.execute_scenario(args.id)
                self.formatter.success(f"Scenario execution started: {execution_id}")
                
                # Wait for completion or timeout
                timeout = 300  # 5 minutes
                start_time = time.time()
                
                while time.time() - start_time < timeout:
                    execution = dashboard.executions.get(execution_id)
                    if execution and execution.state.value in ["idle", "error"]:
                        break
                    await asyncio.sleep(2)
                
                # Get final results
                details = await dashboard.get_execution_details(execution_id)
                self.formatter.info(f"Execution completed: {details['execution']['state']}")
                
            elif args.action == "delete":
                if not args.id:
                    self.formatter.error("--id required for delete")
                    return 1
                
                if args.id in dashboard.scenarios:
                    del dashboard.scenarios[args.id]
                    self.formatter.success(f"Scenario deleted: {args.id}")
                else:
                    self.formatter.error(f"Scenario not found: {args.id}")
                    return 1
            
            return 0
            
        except Exception as e:
            self.formatter.error(f"Scenario management failed: {e}")
            return 1
    
    async def _handle_replay(self, args):
        """Handle replay command"""
        try:
            from virtualization import VirtualizationConfig
            engine = get_virtualization_engine()
            
            if not engine.is_initialized:
                await engine.initialize()
            
            if not args.recording_id:
                self.formatter.error("--recording-id required for replay")
                return 1
            
            replay_engine = engine.replay_engine
            
            # Start replay
            from virtualization.time_acceleration import ReplayMode
            mode = ReplayMode(args.mode)
            
            success = await replay_engine.start_replay(args.recording_id, mode)
            
            if success:
                self.formatter.success(f"Replay started: {args.recording_id}")
                self.formatter.info(f"Mode: {args.mode}, Speed: {args.speed}x")
                
                # Wait for replay to complete or user interrupt
                while replay_engine.is_replaying:
                    await asyncio.sleep(1)
            else:
                self.formatter.error("Failed to start replay")
                return 1
            
            return 0
            
        except Exception as e:
            self.formatter.error(f"Replay failed: {e}")
            return 1
    
    async def _handle_metrics(self, args):
        """Handle metrics command"""
        try:
            from virtualization import VirtualizationConfig
            engine = get_virtualization_engine()
            
            if not engine.is_initialized:
                await engine.initialize()
            
            reporter = engine.metrics_reporter
            
            if args.action == "dashboard":
                dashboard_data = await reporter.generate_real_time_dashboard()
                self.formatter.info("Real-time Dashboard:")
                print(json.dumps(dashboard_data, indent=2))
                
            elif args.action == "report":
                period = args.period or "24h"
                self.formatter.info(f"Generating metrics report for period: {period}")
                
                # Parse period
                if period.endswith('h'):
                    hours = int(period[:-1])
                    report_data = await reporter.generate_hourly_report()
                elif period.endswith('d'):
                    days = int(period[:-1])
                    report_data = await reporter.generate_daily_summary()
                else:
                    self.formatter.error("Invalid period format. Use 'Nh' or 'Nd'")
                    return 1
                
                print(json.dumps(report_data, indent=2))
                
            elif args.action == "export":
                format_type = args.format
                self.formatter.info(f"Exporting metrics in {format_type} format...")
                
                export_data = await reporter.export_metrics(format_type)
                
                if args.output:
                    with open(args.output, 'w') as f:
                        f.write(export_data)
                    self.formatter.success(f"Metrics exported to: {args.output}")
                else:
                    print(export_data)
            
            return 0
            
        except Exception as e:
            self.formatter.error(f"Metrics command failed: {e}")
            return 1

def main():
    """Main entry point"""
    cli = MockDataGeneratorCLI()
    cli.setup_parser()
    args = cli.parser.parse_args()
    
    # Execute command
    exit_code = asyncio.run(cli.execute_command(args))
    sys.exit(exit_code)

if __name__ == "__main__":
    main()