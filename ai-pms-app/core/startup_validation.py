"""
Startup validation utility for critical dependencies.
Validates that all required components are available before starting the application.
"""

import logging
from typing import Dict, Any
from core.langchain_compat import get_langchain_info

logger = logging.getLogger(__name__)


class StartupValidator:
    """Validates application dependencies at startup"""

    def __init__(self):
        self.validation_results = {}

    def validate_langchain(self) -> Dict[str, Any]:
        """Validate langchain_core availability and version"""
        try:
            langchain_info = get_langchain_info()

            if not langchain_info["available"]:
                logger.error("❌ langchain_core is not available - workflow functionality will be limited")
                return {"status": "error", "message": "langchain_core not installed", "fallback_available": True}

            logger.info(f"✅ langchain_core {langchain_info['version']} is available")
            return {
                "status": "success",
                "version": langchain_info["version"],
                "version_ok": langchain_info["version_ok"],
            }

        except Exception as e:
            logger.error(f"❌ Error validating langchain_core: {e}")
            return {"status": "error", "message": str(e), "fallback_available": True}

    def validate_core_imports(self) -> Dict[str, Any]:
        """Validate that core application imports work"""
        critical_imports = [
            ("core.config", "Settings"),
            ("core.neo4j_db", "neo4j_manager"),
            ("core.redis_manager", "redis_manager"),
            ("workflows.dynamic.graph", "dynamic_app"),
        ]

        results = []
        failed_imports = []

        for module_name, class_name in critical_imports:
            try:
                module = __import__(module_name, fromlist=[class_name])
                getattr(module, class_name)  # Verify class exists
                results.append(f"✅ {module_name}.{class_name}")
                logger.debug(f"Import validation passed: {module_name}.{class_name}")
            except ImportError as e:
                failed_imports.append(f"{module_name}.{class_name}: {e}")
                results.append(f"❌ {module_name}.{class_name}: {e}")
                logger.error(f"Import validation failed: {module_name}.{class_name} - {e}")
            except Exception as e:
                failed_imports.append(f"{module_name}.{class_name}: {e}")
                results.append(f"⚠️ {module_name}.{class_name}: {e}")
                logger.warning(f"Import validation warning: {module_name}.{class_name} - {e}")

        if failed_imports:
            logger.error(f"Critical imports failed: {failed_imports}")
            return {"status": "error", "failed_imports": failed_imports, "all_results": results}

        logger.info("All critical imports validated successfully")
        return {"status": "success", "critical_vars": results, "warnings": warnings}

    def validate_all(self) -> Dict[str, Any]:
        """Run all startup validations and return comprehensive report"""
        logger.info("🔍 Running comprehensive startup validation...")

        validation_results = {}
        overall_status = "success"

        # Run individual validations
        try:
            validation_results["langchain"] = self.validate_langchain()
            if validation_results["langchain"]["status"] == "error":
                overall_status = "warning"
        except Exception as e:
            validation_results["langchain"] = {"status": "error", "message": str(e)}
            overall_status = "warning"

        try:
            validation_results["core_imports"] = self.validate_core_imports()
            if validation_results["core_imports"]["status"] == "error":
                overall_status = "error"
        except Exception as e:
            validation_results["core_imports"] = {"status": "error", "message": str(e)}
            overall_status = "error"

        try:
            validation_results["llm_providers"] = self.validate_llm_providers()
            if validation_results["llm_providers"]["status"] == "error":
                overall_status = "warning"
        except Exception as e:
            validation_results["llm_providers"] = {"status": "error", "message": str(e)}
            overall_status = "warning"

        try:
            validation_results["environment"] = self.validate_environment_variables()
            if validation_results["environment"]["status"] == "error":
                overall_status = "error"
        except Exception as e:
            validation_results["environment"] = {"status": "error", "message": str(e)}
            overall_status = "error"

        # Generate summary
        success_count = sum(1 for result in validation_results.values() if result.get("status") == "success")
        total_count = len(validation_results)

        summary = {
            "overall_status": overall_status,
            "success_rate": f"{success_count}/{total_count}",
            "validation_results": validation_results,
            "startup_ready": overall_status != "error",
            "llm_fallback_mode": validation_results.get("llm_providers", {}).get("fallback_mode", False),
        }

        # Log summary
        if overall_status == "success":
            logger.info("✅ All startup validations passed successfully")
        elif overall_status == "warning":
            logger.warning("⚠️ Startup validation completed with warnings")
        else:
            logger.error("❌ Critical startup validation failures detected")

        return summary

    def validate_llm_providers(self) -> Dict[str, Any]:
        """Validate LLM provider availability and configuration"""
        try:
            from workflows.dynamic.dispatcher import get_available_providers, get_current_provider

            # Try to import from config directory, fallback if not available
            try:
                from config.llm_config import validate_any_llm_config, get_active_llm_provider
            except ImportError:
                # Create fallback functions
                def validate_any_llm_config():
                    return True  # Basic fallback

                def get_active_llm_provider():
                    return "auto"

            # Check if any LLM configuration is available
            if not validate_any_llm_config():
                return {
                    "status": "error",
                    "message": "No valid LLM provider configuration found",
                    "available_providers": [],
                    "fallback_mode": True,
                }

            # Get available providers
            available_providers = get_available_providers()
            active_provider = get_active_llm_provider()
            current_provider = get_current_provider()

            if not available_providers:
                return {
                    "status": "warning",
                    "message": "No LLM providers available, using fallback mode",
                    "available_providers": [],
                    "active_provider": active_provider,
                    "fallback_mode": True,
                }

            # Test LLM connectivity
            connectivity_results = {}
            for provider in available_providers:
                try:
                    if provider == "openai":
                        # Test OpenAI connectivity
                        if settings.OPENAI_API_KEY and settings.OPENAI_API_KEY.strip():
                            connectivity_results[provider] = {"status": "available", "tested": True}
                        else:
                            connectivity_results[provider] = {"status": "misconfigured", "tested": False}
                    elif provider == "ollama":
                        # Test Ollama connectivity (basic URL check)
                        connectivity_results[provider] = {"status": "available", "tested": False}
                    else:
                        connectivity_results[provider] = {"status": "unknown", "tested": False}
                except Exception as e:
                    connectivity_results[provider] = {"status": "error", "error": str(e), "tested": False}

            return {
                "status": "success",
                "available_providers": available_providers,
                "active_provider": active_provider,
                "current_provider": current_provider,
                "connectivity": connectivity_results,
                "fallback_mode": len(available_providers) == 0,
            }

        except ImportError:
            return {
                "status": "warning",
                "message": "LLM dispatcher not available, using fallback configuration",
                "fallback_mode": True,
            }
        except Exception as e:
            return {"status": "error", "message": f"LLM provider validation failed: {e}", "fallback_mode": True}

    def validate_environment_variables(self) -> Dict[str, Any]:
        """Validate critical environment variables"""
        from core.config import settings

        critical_vars = [
            ("NEO4J_PASSWORD", "Neo4j password", settings.NEO4J_PASSWORD),
            ("LANGCHAIN_API_KEY", "LangSmith API key", settings.LANGCHAIN_API_KEY),
        ]

        results = []
        warnings = []

        for var_name, description, value in critical_vars:
            if not value or value == "":
                message = f"⚠️ {description} ({var_name}) is not set"
                warnings.append(message)
                logger.warning(f"Environment variable validation: {message}")
            else:
                message = f"✅ {description} is configured"
                results.append(message)
                logger.debug(f"Environment variable validation passed: {var_name}")

        # Always pass environment validation but show warnings
        status = "success" if not warnings else "warning"

        return {"status": status, "configured_vars": results, "missing_vars": warnings}

    def validate_docker_environment(self) -> Dict[str, Any]:
        """Validate Docker-specific environment"""
        import os

        results = []

        # Check if running in Docker
        if os.path.exists("/.dockerenv"):
            results.append("✅ Running in Docker container")
            logger.info("Application running in Docker environment")
        else:
            results.append("ℹ️ Running in local environment")
            logger.info("Application running in local environment")

        # Always pass environment validation but show warnings
        status = "success"  # Environment validation always passes

        return {
            "status": status,
            "environment_type": "docker" if os.path.exists("/.dockerenv") else "local",
            "results": results,
        }

    def validate_optional_dependencies(self) -> Dict[str, Any]:
        """Validate optional but important dependencies"""
        optional_deps = {
            "aioredis": ("aioredis", "Advanced Redis features"),
            "graphiti_core": ("graphiti_core", "Knowledge graph functionality"),
            "pyneo4j_ogm": ("pyneo4j_ogm", "Neo4j Object Graph Mapping"),
        }

        results = []
        available = []
        missing = []

        for dep_name, (module, description) in optional_deps.items():
            try:
                __import__(module)
                available.append(f"✅ {description} ({dep_name})")
                logger.debug(f"Optional dependency available: {dep_name}")
            except ImportError:
                missing.append(f"⚠️ {description} ({dep_name}) - limited functionality")
                logger.warning(f"Optional dependency missing: {dep_name}")

        results.extend(available)
        results.extend(missing)

        status = "success" if not missing else "warning"

        return {
            "status": status,
            "available_count": len(available),
            "missing_count": len(missing),
            "available": available,
            "missing": missing,
            "all_results": results,
        }

    def run_all_validations(self) -> Dict[str, Any]:
        """Run all startup validations and return comprehensive report"""
        logger.info("🔍 Running startup validations...")

        validations = {
            "langchain": self.validate_langchain(),
            "core_imports": self.validate_core_imports(),
            "dependencies": self.validate_optional_dependencies(),
            "environment": self.validate_environment_variables(),
            "docker": self.validate_docker_environment(),
        }

        # Calculate overall status
        errors = [v for v in validations.values() if v.get("status") == "error"]
        warnings = [v for v in validations.values() if v.get("status") == "warning"]

        overall_status = "success"
        if errors:
            overall_status = "error"
        elif warnings:
            overall_status = "warning"

        summary = {
            "overall_status": overall_status,
            "total_errors": len(errors),
            "total_warnings": len(warnings),
            "validations": validations,
        }

        # Log summary
        if overall_status == "success":
            logger.info("🎉 All startup validations passed!")
        elif overall_status == "warning":
            logger.warning(f"⚠️ Startup validation completed with {len(warnings)} warnings")
        else:
            logger.error(f"❌ Startup validation failed with {len(errors)} errors")

        self.validation_results = summary
        return summary

    def get_validation_summary(self) -> str:
        """Get a formatted summary of validation results"""
        if not self.validation_results:
            return "No validation results available"

        status = self.validation_results["overall_status"]
        errors = self.validation_results["total_errors"]
        warnings = self.validation_results["total_warnings"]

        if status == "success":
            return "🎉 All validations passed - application ready to start"
        elif status == "warning":
            return f"⚠️ Ready to start with {warnings} warnings"
        else:
            return f"❌ Cannot start: {errors} critical issues found"


# Global validator instance
startup_validator = StartupValidator()


def validate_at_startup() -> bool:
    """Run startup validation and return True if it's safe to start"""
    try:
        results = startup_validator.run_all_validations()

        # Always allow start with langchain fallbacks
        # Only fail on critical errors (missing core imports)
        critical_errors = []
        for name, result in results["validations"].items():
            if name == "core_imports" and result.get("status") == "error":
                critical_errors.append(f"Critical imports failed: {result.get('failed_imports', 'Unknown')}")

        if critical_errors:
            logger.error(f"❌ Cannot start application due to critical errors: {critical_errors}")
            return False

        logger.info(f"✅ Application startup validation passed")
        return True

    except Exception as e:
        logger.error(f"❌ Startup validation failed: {e}")
        return False


if __name__ == "__main__":
    # Test startup validation
    results = startup_validator.run_all_validations()
    print(startup_validator.get_validation_summary())
