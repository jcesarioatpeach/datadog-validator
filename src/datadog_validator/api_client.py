"""Datadog API client for telemetry validation."""

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta

from datadog_api_client import ApiClient, Configuration
from datadog_api_client.v2.api.logs_api import LogsApi
from datadog_api_client.v2.api.metrics_api import MetricsApi
from datadog_api_client.v2.api.service_definition_api import ServiceDefinitionApi
from datadog_api_client.v2.model.logs_list_request import LogsListRequest
from datadog_api_client.v2.model.logs_list_request_page import LogsListRequestPage
from datadog_api_client.v2.model.logs_query_filter import LogsQueryFilter
from datadog_api_client.v2.model.logs_sort import LogsSort
from datadog_api_client.v2.model.metrics_data_source import MetricsDataSource
from datadog_api_client.v2.model.metrics_timeseries_query import MetricsTimeseriesQuery
from datadog_api_client.v2.model.query_formula import QueryFormula
from datadog_api_client.v2.model.timeseries_formula_query_request import TimeseriesFormulaQueryRequest
from datadog_api_client.v2.model.timeseries_formula_request import TimeseriesFormulaRequest
from datadog_api_client.v2.model.timeseries_formula_request_attributes import (
    TimeseriesFormulaRequestAttributes,
)
from datadog_api_client.v2.model.timeseries_formula_request_queries import (
    TimeseriesFormulaRequestQueries,
)

logger = logging.getLogger(__name__)


@dataclass
class FeatureCheckResult:
    """Result of a telemetry feature check."""

    enabled: bool
    details: str
    last_seen: datetime | None = None
    metrics_found: list[str] | None = None
    error: str | None = None


class DatadogAPIClient:
    """Client for validating Datadog telemetry via API."""

    def __init__(self: "DatadogAPIClient", api_key: str, app_key: str) -> None:
        """Initialize the Datadog API client.

        Args:
            api_key: Datadog API key
            app_key: Datadog application key
        """
        self.configuration = Configuration()
        self.configuration.api_key["apiKeyAuth"] = api_key
        self.configuration.api_key["appKeyAuth"] = app_key

    def _get_time_range(self: "DatadogAPIClient", hours: int = 1) -> tuple[int, int]:
        """Get time range in milliseconds for queries.

        Args:
            hours: Number of hours to look back (default: 1)

        Returns:
            Tuple of (from_time, to_time) in milliseconds since epoch
        """
        to_time = datetime.now()
        from_time = to_time - timedelta(hours=hours)

        return int(from_time.timestamp() * 1000), int(to_time.timestamp() * 1000)

    def check_runtime_metrics(self: "DatadogAPIClient", service: str, env: str) -> FeatureCheckResult:
        """Check if Python runtime metrics are being sent.

        Args:
            service: Service name
            env: Environment name

        Returns:
            FeatureCheckResult with runtime metrics status
        """
        from_time, to_time = self._get_time_range()

        # Python runtime metrics to check for
        runtime_metrics = [
            "runtime.python.cpu.percent",
            "runtime.python.mem.rss",
            "runtime.python.gc.gen0.count",
        ]

        found_metrics = []

        try:
            with ApiClient(self.configuration) as api_client:
                api_instance = MetricsApi(api_client)

                for metric in runtime_metrics:
                    # Query for this specific runtime metric
                    query = f"avg:{metric}{{service:{service},env:{env}}}"

                    body = TimeseriesFormulaQueryRequest(
                        data=TimeseriesFormulaRequest(
                            attributes=TimeseriesFormulaRequestAttributes(
                                formulas=[QueryFormula(formula="a")],
                                _from=from_time,
                                interval=300000,  # 5 minutes
                                queries=TimeseriesFormulaRequestQueries(
                                    [
                                        MetricsTimeseriesQuery(
                                            data_source=MetricsDataSource.METRICS,
                                            query=query,
                                            name="a",
                                        )
                                    ]
                                ),
                                to=to_time,
                            ),
                            type="timeseries_request",
                        ),
                    )

                    try:
                        response = api_instance.query_timeseries_data(body=body)

                        # Check if we got data back
                        if (
                            response.data
                            and response.data.attributes
                            and response.data.attributes.series
                            and len(response.data.attributes.series) > 0
                        ):
                            found_metrics.append(metric)
                    except Exception as e:
                        logger.debug(f"Metric {metric} not found: {e}")
                        continue

            if found_metrics:
                return FeatureCheckResult(
                    enabled=True,
                    details=f"Found {len(found_metrics)}/{len(runtime_metrics)} runtime metrics",
                    last_seen=datetime.now(),
                    metrics_found=found_metrics,
                )
            else:
                return FeatureCheckResult(
                    enabled=False,
                    details="No runtime metrics found in the last hour",
                )

        except Exception as e:
            logger.error(f"Error checking runtime metrics: {e}")
            return FeatureCheckResult(
                enabled=False,
                details="Error querying runtime metrics",
                error=str(e),
            )

    def check_log_correlation(self: "DatadogAPIClient", service: str, env: str) -> FeatureCheckResult:
        """Check if logs are correlated with traces.

        Args:
            service: Service name
            env: Environment name

        Returns:
            FeatureCheckResult with log correlation status
        """
        from_time, to_time = self._get_time_range()

        try:
            with ApiClient(self.configuration) as api_client:
                api_instance = LogsApi(api_client)

                # Query for logs with trace correlation fields
                body = LogsListRequest(
                    filter=LogsQueryFilter(
                        query=f"service:{service} env:{env} @dd.trace_id:*",
                        _from=datetime.fromtimestamp(from_time / 1000).isoformat(),
                        to=datetime.fromtimestamp(to_time / 1000).isoformat(),
                    ),
                    page=LogsListRequestPage(limit=1),  # Just need to know if any exist
                    sort=LogsSort.TIMESTAMP_DESCENDING,
                )

                response = api_instance.list_logs(body=body)

                if response.data and len(response.data) > 0:
                    return FeatureCheckResult(
                        enabled=True,
                        details="Found logs with trace correlation (dd.trace_id field present)",
                        last_seen=datetime.now(),
                    )
                else:
                    return FeatureCheckResult(
                        enabled=False,
                        details="No logs with trace correlation found in the last hour",
                    )

        except Exception as e:
            logger.error(f"Error checking log correlation: {e}")
            return FeatureCheckResult(
                enabled=False,
                details="Error querying logs",
                error=str(e),
            )

    def check_distributed_tracing(self: "DatadogAPIClient", service: str, env: str) -> FeatureCheckResult:
        """Check if distributed tracing is working.

        Args:
            service: Service name
            env: Environment name

        Returns:
            FeatureCheckResult with tracing status
        """
        from_time, to_time = self._get_time_range()

        try:
            with ApiClient(self.configuration) as api_client:
                api_instance = MetricsApi(api_client)

                # Query for trace metrics
                query = f"sum:trace.flask.request.hits{{service:{service},env:{env}}}.as_count()"

                body = TimeseriesFormulaQueryRequest(
                    data=TimeseriesFormulaRequest(
                        attributes=TimeseriesFormulaRequestAttributes(
                            formulas=[QueryFormula(formula="a")],
                            _from=from_time,
                            interval=300000,
                            queries=TimeseriesFormulaRequestQueries(
                                [
                                    MetricsTimeseriesQuery(
                                        data_source=MetricsDataSource.METRICS,
                                        query=query,
                                        name="a",
                                    )
                                ]
                            ),
                            to=to_time,
                        ),
                        type="timeseries_request",
                    ),
                )

                response = api_instance.query_timeseries_data(body=body)

                if (
                    response.data
                    and response.data.attributes
                    and response.data.attributes.series
                    and len(response.data.attributes.series) > 0
                ):
                    return FeatureCheckResult(
                        enabled=True,
                        details="Found trace data (trace.flask.request.hits)",
                        last_seen=datetime.now(),
                    )
                else:
                    return FeatureCheckResult(
                        enabled=False,
                        details="No trace data found in the last hour",
                    )

        except Exception as e:
            logger.error(f"Error checking distributed tracing: {e}")
            return FeatureCheckResult(
                enabled=False,
                details="Error querying trace metrics",
                error=str(e),
            )

    def check_git_metadata(self: "DatadogAPIClient", service: str, env: str) -> FeatureCheckResult:
        """Check if git metadata (source code linking) is present in traces.

        Args:
            service: Service name
            env: Environment name

        Returns:
            FeatureCheckResult with git metadata status
        """
        # Note: This requires querying actual trace data, not just metrics
        # The Datadog API v2 doesn't have a simple endpoint for this
        # We'd need to use the Search Spans API which requires more complex setup

        # For now, we'll check via ServiceDefinition API if available
        try:
            with ApiClient(self.configuration) as api_client:
                api_instance = ServiceDefinitionApi(api_client)

                try:
                    response = api_instance.get_service_definition(f"schema-v2-{service}")

                    if response.data and response.data.attributes:
                        # Check if git repo info is present
                        attrs = response.data.attributes
                        if hasattr(attrs, "integrations") and attrs.integrations:
                            # Check for source code integration
                            return FeatureCheckResult(
                                enabled=True,
                                details="Service definition includes source code metadata",
                            )

                except Exception:
                    pass

            # If ServiceDefinition doesn't work, we'd need to check trace tags
            # For now, return unknown status
            return FeatureCheckResult(
                enabled=False,
                details="Unable to verify git metadata via API (would need trace inspection)",
            )

        except Exception as e:
            logger.error(f"Error checking git metadata: {e}")
            return FeatureCheckResult(
                enabled=False,
                details="Error checking service definition",
                error=str(e),
            )

    def check_version_tagging(self: "DatadogAPIClient", service: str, env: str) -> FeatureCheckResult:
        """Check if version tagging is present.

        Args:
            service: Service name
            env: Environment name

        Returns:
            FeatureCheckResult with version tagging status
        """
        try:
            with ApiClient(self.configuration) as api_client:
                api_instance = ServiceDefinitionApi(api_client)

                try:
                    response = api_instance.get_service_definition(f"schema-v2-{service}")

                    if response.data and response.data.attributes:
                        attrs = response.data.attributes
                        if hasattr(attrs, "tags") and attrs.tags:
                            # Check for version tag
                            for tag in attrs.tags:
                                if tag.startswith("version:"):
                                    version = tag.split(":", 1)[1]
                                    return FeatureCheckResult(
                                        enabled=True,
                                        details=f"Version tagging enabled: {version}",
                                    )

                except Exception:
                    pass

            # Fallback: check metrics for version tag
            from_time, to_time = self._get_time_range()

            with ApiClient(self.configuration) as api_client:
                api_instance = MetricsApi(api_client)

                query = f"avg:trace.flask.request.hits{{service:{service},env:{env}}} by {{version}}"

                body = TimeseriesFormulaQueryRequest(
                    data=TimeseriesFormulaRequest(
                        attributes=TimeseriesFormulaRequestAttributes(
                            formulas=[QueryFormula(formula="a")],
                            _from=from_time,
                            interval=300000,
                            queries=TimeseriesFormulaRequestQueries(
                                [
                                    MetricsTimeseriesQuery(
                                        data_source=MetricsDataSource.METRICS,
                                        query=query,
                                        name="a",
                                    )
                                ]
                            ),
                            to=to_time,
                        ),
                        type="timeseries_request",
                    ),
                )

                response = api_instance.query_timeseries_data(body=body)

                if (
                    response.data
                    and response.data.attributes
                    and response.data.attributes.series
                    and len(response.data.attributes.series) > 0
                ):
                    # Check if series have version tag
                    for series in response.data.attributes.series:
                        if hasattr(series, "group_tags") and series.group_tags:
                            for tag in series.group_tags:
                                if tag.startswith("version:"):
                                    version = tag.split(":", 1)[1]
                                    return FeatureCheckResult(
                                        enabled=True,
                                        details=f"Version tagging found in metrics: {version}",
                                        last_seen=datetime.now(),
                                    )

            return FeatureCheckResult(
                enabled=False,
                details="No version tag found in service definition or metrics",
            )

        except Exception as e:
            logger.error(f"Error checking version tagging: {e}")
            return FeatureCheckResult(
                enabled=False,
                details="Error checking version tagging",
                error=str(e),
            )

    def check_error_tracking(self: "DatadogAPIClient", service: str, env: str) -> FeatureCheckResult:
        """Check if error tracking is working.

        Args:
            service: Service name
            env: Environment name

        Returns:
            FeatureCheckResult with error tracking status
        """
        from_time, to_time = self._get_time_range()

        try:
            with ApiClient(self.configuration) as api_client:
                api_instance = MetricsApi(api_client)

                # Query for error metrics
                query = f"sum:trace.flask.request.errors{{service:{service},env:{env}}}.as_count()"

                body = TimeseriesFormulaQueryRequest(
                    data=TimeseriesFormulaRequest(
                        attributes=TimeseriesFormulaRequestAttributes(
                            formulas=[QueryFormula(formula="a")],
                            _from=from_time,
                            interval=300000,
                            queries=TimeseriesFormulaRequestQueries(
                                [
                                    MetricsTimeseriesQuery(
                                        data_source=MetricsDataSource.METRICS,
                                        query=query,
                                        name="a",
                                    )
                                ]
                            ),
                            to=to_time,
                        ),
                        type="timeseries_request",
                    ),
                )

                response = api_instance.query_timeseries_data(body=body)

                # Check if error metric exists (even if count is 0)
                if (
                    response.data
                    and response.data.attributes
                    and response.data.attributes.series
                    and len(response.data.attributes.series) > 0
                ):
                    return FeatureCheckResult(
                        enabled=True,
                        details="Error tracking metric found (trace.flask.request.errors)",
                        last_seen=datetime.now(),
                    )
                else:
                    return FeatureCheckResult(
                        enabled=False,
                        details="No error tracking data found (might be working but no errors occurred)",
                    )

        except Exception as e:
            logger.error(f"Error checking error tracking: {e}")
            return FeatureCheckResult(
                enabled=False,
                details="Error querying error metrics",
                error=str(e),
            )

    def check_infrastructure_monitoring(self: "DatadogAPIClient", service: str, env: str) -> FeatureCheckResult:
        """Check if infrastructure monitoring is working.

        Args:
            service: Service name
            env: Environment name

        Returns:
            FeatureCheckResult with infrastructure monitoring status
        """
        from_time, to_time = self._get_time_range()

        # System metrics to check for
        system_metrics = [
            "system.cpu.user",
            "system.mem.used",
            "docker.cpu.usage",
        ]

        found_metrics = []

        try:
            with ApiClient(self.configuration) as api_client:
                api_instance = MetricsApi(api_client)

                for metric in system_metrics:
                    query = f"avg:{metric}{{service:{service}}}"

                    body = TimeseriesFormulaQueryRequest(
                        data=TimeseriesFormulaRequest(
                            attributes=TimeseriesFormulaRequestAttributes(
                                formulas=[QueryFormula(formula="a")],
                                _from=from_time,
                                interval=300000,
                                queries=TimeseriesFormulaRequestQueries(
                                    [
                                        MetricsTimeseriesQuery(
                                            data_source=MetricsDataSource.METRICS,
                                            query=query,
                                            name="a",
                                        )
                                    ]
                                ),
                                to=to_time,
                            ),
                            type="timeseries_request",
                        ),
                    )

                    try:
                        response = api_instance.query_timeseries_data(body=body)

                        if (
                            response.data
                            and response.data.attributes
                            and response.data.attributes.series
                            and len(response.data.attributes.series) > 0
                        ):
                            found_metrics.append(metric)
                    except Exception:
                        continue

            if found_metrics:
                return FeatureCheckResult(
                    enabled=True,
                    details=f"Found {len(found_metrics)}/{len(system_metrics)} system metrics",
                    last_seen=datetime.now(),
                    metrics_found=found_metrics,
                )
            else:
                return FeatureCheckResult(
                    enabled=False,
                    details="No infrastructure metrics found in the last hour",
                )

        except Exception as e:
            logger.error(f"Error checking infrastructure monitoring: {e}")
            return FeatureCheckResult(
                enabled=False,
                details="Error querying infrastructure metrics",
                error=str(e),
            )

    def check_log_management(self: "DatadogAPIClient", service: str, env: str) -> FeatureCheckResult:
        """Check if logs are being collected.

        Args:
            service: Service name
            env: Environment name

        Returns:
            FeatureCheckResult with log management status
        """
        from_time, to_time = self._get_time_range()

        try:
            with ApiClient(self.configuration) as api_client:
                api_instance = LogsApi(api_client)

                body = LogsListRequest(
                    filter=LogsQueryFilter(
                        query=f"service:{service} env:{env}",
                        _from=datetime.fromtimestamp(from_time / 1000).isoformat(),
                        to=datetime.fromtimestamp(to_time / 1000).isoformat(),
                    ),
                    page=LogsListRequestPage(limit=1),
                    sort=LogsSort.TIMESTAMP_DESCENDING,
                )

                response = api_instance.list_logs(body=body)

                if response.data and len(response.data) > 0:
                    return FeatureCheckResult(
                        enabled=True,
                        details="Logs are being collected",
                        last_seen=datetime.now(),
                    )
                else:
                    return FeatureCheckResult(
                        enabled=False,
                        details="No logs found in the last hour",
                    )

        except Exception as e:
            logger.error(f"Error checking log management: {e}")
            return FeatureCheckResult(
                enabled=False,
                details="Error querying logs",
                error=str(e),
            )

    def validate_service(
        self: "DatadogAPIClient",
        service: str,
        env: str,
    ) -> dict[str, FeatureCheckResult]:
        """Validate all telemetry features for a service in an environment.

        Args:
            service: Service name
            env: Environment name

        Returns:
            Dictionary mapping feature names to check results
        """
        logger.info(f"Validating {service} in {env}")

        results = {
            "runtime_metrics": self.check_runtime_metrics(service, env),
            "log_correlation": self.check_log_correlation(service, env),
            "distributed_tracing": self.check_distributed_tracing(service, env),
            "error_tracking": self.check_error_tracking(service, env),
            "infrastructure_monitoring": self.check_infrastructure_monitoring(service, env),
            "log_management": self.check_log_management(service, env),
            "version_tagging": self.check_version_tagging(service, env),
            "link_source_code": self.check_git_metadata(service, env),
        }

        # Note: Live Debugger and Dynamic Instrumentation don't have direct API checks
        # These would need to be validated via local config inspection
        results["live_debugger"] = FeatureCheckResult(
            enabled=False,
            details="Live Debugger requires local config check (DD_DYNAMIC_INSTRUMENTATION_ENABLED)",
        )
        results["dynamic_instrumentation"] = FeatureCheckResult(
            enabled=False,
            details="Dynamic Instrumentation requires local config check",
        )

        return results
