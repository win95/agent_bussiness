"""
Performance and Load Testing for Hotel AI v1 API
Tests response times, throughput, and resource utilization
"""

import pytest
import asyncio
import time
import threading
import queue
import psutil
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Dict, Any
from fastapi.testclient import TestClient


class TestPerformanceBaselines:
    """Establish performance baselines for v1 API endpoints"""
    
    def test_models_endpoint_performance(self, test_client: TestClient):
        """Test /v1/models response time baseline"""
        response_times = []
        
        # Make 10 requests and measure response times
        for _ in range(10):
            start_time = time.time()
            response = test_client.get("/v1/models")
            end_time = time.time()
            
            assert response.status_code == 200
            response_times.append(end_time - start_time)
        
        # Calculate statistics
        avg_time = sum(response_times) / len(response_times)
        p95_time = sorted(response_times)[int(len(response_times) * 0.95)]
        p99_time = sorted(response_times)[int(len(response_times) * 0.99)]
        
        # Performance assertions
        assert avg_time < 0.1, f"Average response time too high: {avg_time:.3f}s"
        assert p95_time < 0.2, f"P95 response time too high: {p95_time:.3f}s"
        assert p99_time < 0.3, f"P99 response time too high: {p99_time:.3f}s"
        
        print(f"/v1/models performance: avg={avg_time:.3f}s, p95={p95_time:.3f}s, p99={p99_time:.3f}s")
    
    def test_tools_endpoint_performance(self, test_client: TestClient):
        """Test /v1/tools response time baseline"""
        response_times = []
        
        for _ in range(10):
            start_time = time.time()
            response = test_client.get("/v1/tools")
            end_time = time.time()
            
            assert response.status_code == 200
            response_times.append(end_time - start_time)
        
        avg_time = sum(response_times) / len(response_times)
        p95_time = sorted(response_times)[int(len(response_times) * 0.95)]
        
        assert avg_time < 0.2, f"Average response time too high: {avg_time:.3f}s"
        assert p95_time < 0.3, f"P95 response time too high: {p95_time:.3f}s"
        
        print(f"/v1/tools performance: avg={avg_time:.3f}s, p95={p95_time:.3f}s")
    
    def test_health_endpoint_performance(self, test_client: TestClient):
        """Test /v1/health response time baseline"""
        response_times = []
        
        for _ in range(10):
            start_time = time.time()
            response = test_client.get("/v1/health")
            end_time = time.time()
            
            assert response.status_code == 200
            response_times.append(end_time - start_time)
        
        avg_time = sum(response_times) / len(response_times)
        assert avg_time < 0.05, f"Health check too slow: {avg_time:.3f}s"
        
        print(f"/v1/health performance: avg={avg_time:.3f}s")


class TestConcurrentLoad:
    """Test API performance under concurrent load"""
    
    def test_concurrent_chat_requests(self, test_client: TestClient):
        """Test handling multiple concurrent chat completion requests"""
        num_concurrent = 20
        results = queue.Queue()
        
        def make_request(request_id):
            request_data = {
                "model": "hotel-ai",
                "messages": [{"role": "user", "content": f"Test message {request_id}"}],
                "temperature": 0.1,
                "max_tokens": 50
            }
            
            start_time = time.time()
            response = test_client.post(
                "/v1/chat/completions",
                json=request_data,
                headers={"Content-Type": "application/json"}
            )
            end_time = time.time()
            
            results.put({
                "request_id": request_id,
                "status_code": response.status_code,
                "response_time": end_time - start_time,
                "success": response.status_code == 200
            })
        
        # Create and start threads
        threads = []
        start_time = time.time()
        
        for i in range(num_concurrent):
            thread = threading.Thread(target=make_request, args=(i,))
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join()
        
        total_time = time.time() - start_time
        
        # Collect results
        all_results = []
        while not results.empty():
            all_results.append(results.get())
        
        successful_requests = [r for r in all_results if r["success"]]
        response_times = [r["response_time"] for r in successful_requests]
        
        # Performance assertions
        success_rate = len(successful_requests) / num_concurrent
        assert success_rate >= 0.8, f"Success rate too low: {success_rate:.2%}"
        
        if response_times:
            avg_response_time = sum(response_times) / len(response_times)
            assert avg_response_time < 3.0, f"Average response time too high under load: {avg_response_time:.3f}s"
        
        throughput = num_concurrent / total_time
        assert throughput >= 5, f"Throughput too low: {throughput:.2f} requests/second"
        
        print(f"Concurrent load test: {num_concurrent} requests in {total_time:.2f}s")
        print(f"Success rate: {success_rate:.2%}, Throughput: {throughput:.2f} req/s")
        if response_times:
            print(f"Average response time: {sum(response_times)/len(response_times):.3f}s")
    
    def test_sustained_load(self, test_client: TestClient):
        """Test API performance under sustained load"""
        duration = 30  # seconds
        target_rps = 5  # requests per second
        results = []
        
        def make_request():
            request_data = {
                "model": "hotel-ai",
                "messages": [{"role": "user", "content": "Sustained load test"}],
                "temperature": 0.1,
                "max_tokens": 30
            }
            
            start_time = time.time()
            response = test_client.post(
                "/v1/chat/completions",
                json=request_data,
                headers={"Content-Type": "application/json"}
            )
            end_time = time.time()
            
            return {
                "timestamp": start_time,
                "status_code": response.status_code,
                "response_time": end_time - start_time,
                "success": response.status_code == 200
            }
        
        start_time = time.time()
        
        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = []
            
            while time.time() - start_time < duration:
                # Submit request at target rate
                future = executor.submit(make_request)
                futures.append(future)
                
                # Rate limiting
                time.sleep(1.0 / target_rps)
            
            # Collect all results
            for future in as_completed(futures):
                try:
                    result = future.result(timeout=10)
                    results.append(result)
                except Exception as e:
                    print(f"Request failed: {e}")
        
        # Analyze results
        successful_requests = [r for r in results if r["success"]]
        success_rate = len(successful_requests) / len(results) if results else 0
        
        if successful_requests:
            response_times = [r["response_time"] for r in successful_requests]
            avg_response_time = sum(response_times) / len(response_times)
            p95_response_time = sorted(response_times)[int(len(response_times) * 0.95)]
            
            print(f"Sustained load test ({duration}s):")
            print(f"Total requests: {len(results)}")
            print(f"Success rate: {success_rate:.2%}")
            print(f"Average response time: {avg_response_time:.3f}s")
            print(f"P95 response time: {p95_response_time:.3f}s")
            
            # Assertions
            assert success_rate >= 0.9, f"Success rate too low: {success_rate:.2%}"
            assert avg_response_time < 2.0, f"Average response time too high: {avg_response_time:.3f}s"
        else:
            pytest.fail("No successful requests in sustained load test")


class TestResourceUtilization:
    """Test system resource utilization under load"""
    
    def test_memory_usage_under_load(self, test_client: TestClient):
        """Test memory usage during high load"""
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Generate load
        for i in range(50):
            request_data = {
                "model": "hotel-ai",
                "messages": [{"role": "user", "content": f"Memory test message {i}"}],
                "temperature": 0.1,
                "max_tokens": 100
            }
            
            response = test_client.post(
                "/v1/chat/completions",
                json=request_data,
                headers={"Content-Type": "application/json"}
            )
            # Don't assert here - we're testing memory usage even if requests fail
        
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = final_memory - initial_memory
        
        print(f"Memory usage: {initial_memory:.1f}MB -> {final_memory:.1f}MB (increase: {memory_increase:.1f}MB)")
        
        # Memory increase should be reasonable (< 200MB for 50 requests)
        assert memory_increase < 200, f"Memory increase too high: {memory_increase:.1f}MB"
    
    def test_cpu_usage_monitoring(self, test_client: TestClient):
        """Monitor CPU usage during load testing"""
        process = psutil.Process(os.getpid())
        
        # Monitor CPU during requests
        cpu_samples = []
        
        def monitor_cpu():
            for _ in range(30):  # Monitor for 3 seconds
                cpu_percent = process.cpu_percent()
                cpu_samples.append(cpu_percent)
                time.sleep(0.1)
        
        # Start monitoring in background
        monitor_thread = threading.Thread(target=monitor_cpu)
        monitor_thread.start()
        
        # Generate load
        for i in range(20):
            request_data = {
                "model": "hotel-ai",
                "messages": [{"role": "user", "content": f"CPU test message {i}"}],
                "temperature": 0.1,
                "max_tokens": 50
            }
            
            test_client.post(
                "/v1/chat/completions",
                json=request_data,
                headers={"Content-Type": "application/json"}
            )
        
        monitor_thread.join()
        
        if cpu_samples:
            avg_cpu = sum(cpu_samples) / len(cpu_samples)
            max_cpu = max(cpu_samples)
            
            print(f"CPU usage: average={avg_cpu:.1f}%, max={max_cpu:.1f}%")
            
            # CPU usage should be reasonable
            assert max_cpu < 95, f"CPU usage spiked too high: {max_cpu:.1f}%"


class TestScalabilityLimits:
    """Test API limits and scalability boundaries"""
    
    def test_large_payload_handling(self, test_client: TestClient):
        """Test handling of large request payloads"""
        # Create a large message
        large_content = "This is a test. " * 5000  # ~80KB
        
        request_data = {
            "model": "hotel-ai",
            "messages": [{"role": "user", "content": large_content}],
            "temperature": 0.1,
            "max_tokens": 100
        }
        
        start_time = time.time()
        response = test_client.post(
            "/v1/chat/completions",
            json=request_data,
            headers={"Content-Type": "application/json"}
        )
        end_time = time.time()
        
        response_time = end_time - start_time
        
        # Should either succeed or fail gracefully
        assert response.status_code in [200, 413, 422, 500]
        
        if response.status_code == 200:
            assert response_time < 10.0, f"Large request took too long: {response_time:.3f}s"
            print(f"Large payload handled successfully in {response_time:.3f}s")
        else:
            print(f"Large payload rejected with status {response.status_code}")
    
    def test_max_concurrent_connections(self, test_client: TestClient):
        """Test maximum concurrent connection handling"""
        max_concurrent = 50
        results = queue.Queue()
        
        def make_request(request_id):
            try:
                request_data = {
                    "model": "hotel-ai",
                    "messages": [{"role": "user", "content": f"Concurrent test {request_id}"}],
                    "temperature": 0.1,
                    "max_tokens": 20
                }
                
                start_time = time.time()
                response = test_client.post(
                    "/v1/chat/completions",
                    json=request_data,
                    headers={"Content-Type": "application/json"},
                    timeout=30.0
                )
                end_time = time.time()
                
                results.put({
                    "request_id": request_id,
                    "status_code": response.status_code,
                    "response_time": end_time - start_time,
                    "timeout": False
                })
            except Exception as e:
                results.put({
                    "request_id": request_id,
                    "status_code": None,
                    "response_time": None,
                    "timeout": "timeout" in str(e).lower()
                })
        
        # Start all threads simultaneously
        threads = []
        for i in range(max_concurrent):
            thread = threading.Thread(target=make_request, args=(i,))
            threads.append(thread)
        
        start_time = time.time()
        
        # Start all threads
        for thread in threads:
            thread.start()
        
        # Wait for completion
        for thread in threads:
            thread.join()
        
        total_time = time.time() - start_time
        
        # Analyze results
        all_results = []
        while not results.empty():
            all_results.append(results.get())
        
        successful_requests = [r for r in all_results if r["status_code"] == 200]
        timeout_requests = [r for r in all_results if r["timeout"]]
        
        success_rate = len(successful_requests) / max_concurrent
        timeout_rate = len(timeout_requests) / max_concurrent
        
        print(f"Max concurrent test ({max_concurrent} requests):")
        print(f"Total time: {total_time:.2f}s")
        print(f"Success rate: {success_rate:.2%}")
        print(f"Timeout rate: {timeout_rate:.2%}")
        print(f"Successful requests: {len(successful_requests)}")
        
        # At least 50% should succeed even at high concurrency
        assert success_rate >= 0.5, f"Success rate too low at max concurrency: {success_rate:.2%}"
        assert timeout_rate < 0.3, f"Timeout rate too high: {timeout_rate:.2%}"


class TestStreamingPerformance:
    """Test streaming endpoint performance"""
    
    def test_streaming_latency(self, test_client: TestClient):
        """Test first chunk latency in streaming responses"""
        request_data = {
            "model": "hotel-ai",
            "messages": [{"role": "user", "content": "Test streaming latency"}],
            "stream": True,
            "temperature": 0.1
        }
        
        start_time = time.time()
        response = test_client.post(
            "/v1/chat/completions",
            json=request_data,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            # Parse streaming response to find first chunk
            content = response.text
            lines = content.split('\n')
            
            first_chunk_time = None
            for line in lines:
                if line.startswith('data: ') and line.strip() != 'data: [DONE]':
                    first_chunk_time = time.time()
                    break
            
            if first_chunk_time:
                first_chunk_latency = first_chunk_time - start_time
                print(f"Streaming first chunk latency: {first_chunk_latency:.3f}s")
                assert first_chunk_latency < 1.0, f"First chunk latency too high: {first_chunk_latency:.3f}s"
            else:
                pytest.fail("No valid chunks found in streaming response")
        else:
            print(f"Streaming request failed with status {response.status_code}")
    
    def test_streaming_throughput(self, test_client: TestClient):
        """Test streaming response throughput"""
        request_data = {
            "model": "hotel-ai",
            "messages": [{"role": "user", "content": "Generate a longer response about hotel amenities"}],
            "stream": True,
            "max_tokens": 200,
            "temperature": 0.1
        }
        
        start_time = time.time()
        response = test_client.post(
            "/v1/chat/completions",
            json=request_data,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            content = response.text
            end_time = time.time()
            
            # Count chunks and content
            lines = content.split('\n')
            data_chunks = [line for line in lines if line.startswith('data: ') and line.strip() != 'data: [DONE]']
            
            total_time = end_time - start_time
            chunks_per_second = len(data_chunks) / total_time if total_time > 0 else 0
            
            print(f"Streaming throughput: {chunks_per_second:.2f} chunks/second")
            print(f"Total chunks: {len(data_chunks)}, Time: {total_time:.3f}s")
            
            # Should have reasonable throughput
            assert chunks_per_second > 0.5, f"Streaming throughput too low: {chunks_per_second:.2f} chunks/s"
        else:
            print(f"Streaming throughput test failed with status {response.status_code}")


# Performance test configuration
@pytest.fixture
def test_client():
    """Create test client for performance testing"""
    from main import app
    return TestClient(app)


@pytest.fixture(autouse=True)
def performance_test_setup():
    """Setup for performance tests"""
    # Ensure consistent test environment
    yield
    # Cleanup if needed
    pass


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s", "--tb=short"])