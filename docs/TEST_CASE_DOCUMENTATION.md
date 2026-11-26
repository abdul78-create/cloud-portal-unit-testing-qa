# Test Specification & Execution Matrix
## AST-Guided Dead-Code Elimination, Mutation Verification & Property-Based Cloud QA Framework (`service.cloud.gov.in`)

**Project:** NIC Cloud Technology Problem Statement-1 (`service.cloud.gov.in`)  
**Student:** Abdul Razzaq (Student ID: `326271`)  
**Date:** 2026-11-26  
**Total Executed Tests:** 264 | **Result:** 264 PASSED (100% Statement & Branch Coverage | 70/70 Mutants Killed)

---

## 1. Module-Level Tests (`tests/test_modules.py` — 33 Tests)

| Test ID | Categorization (Module / Class-Method / Function) | Target Unit / Endpoint | Test Description | Preconditions & Mocks | Input Data | Expected & Possible Test Outcomes (Pass + Error Scenarios) | Status (PASS) |
|---------|--------------------------------------------------|----------------------|-----------------|----------------------|-----------|-------------------------------------------------------------|---------------|
| M-01 | Module | `create_app()` | Verify application factory returns Flask app instance | None | `create_app({"TESTING": True})` | Pass: `isinstance(app, Flask)` is True. Error: Type mismatch if factory fails. | PASS |
| M-02 | Module | `create_app()` | Verify `TESTING` config flag is loaded | Config override dict | `{"TESTING": True}` | Pass: `app.config["TESTING"]` is True. Error: Default False remains if config ignored. | PASS |
| M-03 | Module | `create_app()` | Verify default quota and app configuration values | No config argument passed | `create_app()` | Pass: `MAX_VCPU_PER_DEPT=128`, `MAX_RAM_GB_PER_DEPT=512`, `MAX_STORAGE_GB_PER_DEPT=10240`. | PASS |
| M-04 | Module | `create_app()` | Verify custom configuration dictionary overrides defaults | Override dict supplied | `{"MAX_VCPU_PER_DEPT": 256}` | Pass: `app.config["MAX_VCPU_PER_DEPT"] == 256`. | PASS |
| M-05 | Module | `create_app()` | Verify `SECRET_KEY` is initialized | Flask test app | `app.config["SECRET_KEY"]` | Pass: Equals `"cloud-portal-secret"`. | PASS |
| M-06 | Module | `/api/v1/auth/token` | Verify Auth namespace route registration | Flask `test_client()` | POST bad credentials | Pass: Endpoint resolves and returns `401` (not `404`). | PASS |
| M-07 | Module | `/api/v1/compute/vms` | Verify Compute namespace route registration | Flask `test_client()`, `X-Role: admin` | GET `/api/v1/compute/vms` | Pass: Returns `200` (or `403` if denied); never `404`. | PASS |
| M-08 | Module | `/api/v1/storage/volumes` | Verify Storage namespace route registration | Flask `test_client()`, `X-Role: admin` | GET `/api/v1/storage/volumes` | Pass: Returns `200` (or `403` if denied); never `404`. | PASS |
| M-09 | Module | `/api/v1/network/rules` | Verify Network namespace route registration | Flask `test_client()`, `X-Role: admin` | GET `/api/v1/network/rules` | Pass: Returns `200` (or `403` if denied); never `404`. | PASS |
| M-10 | Module | `/api/v1/quota/<dept>` | Verify Quota namespace route registration | Flask `test_client()` | GET `/api/v1/quota/IT-001` | Pass: Returns `200` (or `400` on bad code); never `404`. | PASS |
| M-11 | Module | `/api/v1/does-not-exist` | Verify unknown API path triggers 404 | Flask `test_client()` | GET `/api/v1/does-not-exist` | Error/Pass: Returns HTTP `404 Not Found`. | PASS |
| M-12 | Module | `/api/v1/swagger.json` | Verify OpenAPI Swagger specification endpoint exists | Flask `test_client()` | GET `/api/v1/swagger.json` | Pass: Returns HTTP `200`. | PASS |
| M-13 | Module | `/api/v1/swagger.json` | Verify Swagger spec returns valid JSON with info/paths | Flask `test_client()` | GET `/api/v1/swagger.json` | Pass: Valid JSON containing `"info"` and `"paths"`. | PASS |
| M-14 | Module | `/api/v1/swagger.json` | Verify Swagger API title metadata | Flask `test_client()` | GET `/api/v1/swagger.json` | Pass: `info.title == "Cloud Self-Service Portal API"`. | PASS |
| M-15 | Module | `/api/v1/swagger.json` | Verify Swagger API version metadata | Flask `test_client()` | GET `/api/v1/swagger.json` | Pass: `info.version == "1.0"`. | PASS |
| M-16 | Module | `/api/v1/swagger.json` | Verify Swagger includes Compute endpoints | Flask `test_client()` | GET `/api/v1/swagger.json` | Pass: `"/compute/vms"` present in `paths`. | PASS |
| M-17 | Module | `/api/v1/swagger.json` | Verify Swagger includes Storage endpoints | Flask `test_client()` | GET `/api/v1/swagger.json` | Pass: `"/storage/volumes"` present in `paths`. | PASS |
| M-18 | Module | `/api/v1/swagger.json` | Verify Swagger includes Network endpoints | Flask `test_client()` | GET `/api/v1/swagger.json` | Pass: `"/network/rules"` present in `paths`. | PASS |
| M-19 | Module | `/api/v1/swagger.json` | Verify Swagger includes response definitions & paths | Flask `test_client()` | GET `/api/v1/swagger.json` | Pass: `"responses"` and `"paths"` keys present. | PASS |
| M-20 | Module | `/api/v1/swagger.json` | Verify Swagger includes Auth token path | Flask `test_client()` | GET `/api/v1/swagger.json` | Pass: `"/auth/token"` present in `paths`. | PASS |
| M-21 | Module | `create_app()` / `app.extensions` | Verify all 12 API models registered in `app.extensions` | Flask test app | `app.extensions["api_models"]` | Pass: 12 models including `auth_token_request` and `vm_request`. | PASS |
| M-22 | Module | `@app.errorhandler(404)` | Verify 404 handler returns JSON payload | Flask `test_client()` | GET `/nonexistent-path-xyz` | Error handled: HTTP `404`, JSON includes `"error"`/`"message"`. | PASS |
| M-23 | Module | Quota endpoint / 400 | Verify 400 returned for invalid department code | Flask `test_client()` | GET `/api/v1/quota/INVALID!!!` | Error handled: HTTP `400 Bad Request`. | PASS |
| M-24 | Module | Compute endpoint / 403 | Verify 403 returned when viewer creates VM | `X-Role: viewer` | POST `/api/v1/compute/vms` | Error handled: HTTP `403 Forbidden`. | PASS |
| M-25 | Module | `@app.errorhandler(401)` | Verify global 401 handler returns JSON 401 | `app.test_request_context()`, `Unauthorized()` | Direct handler call | Error handled: Status `401`. | PASS |
| M-26 | Module | `@app.errorhandler(400)` | Verify global 400 handler returns JSON 400 | `app.test_request_context()`, `BadRequest()` | Direct handler call | Error handled: Status `400`, `error == "Bad Request"`. | PASS |
| M-27 | Module | `@app.errorhandler(403)` | Verify global 403 handler returns JSON 403 | `app.test_request_context()`, `Forbidden()` | Direct handler call | Error handled: Status `403`, `error == "Forbidden"`. | PASS |
| M-28 | Module | `@app.errorhandler(409)` | Verify global 409 handler returns JSON 409 | `app.test_request_context()`, `Conflict()` | Direct handler call | Error handled: Status `409`. | PASS |
| M-29 | Module | `@app.errorhandler(502)` | Verify global 502 handler returns JSON 502 | `app.test_request_context()`, `BadGateway()` | Direct handler call | Error handled: Status `502`. | PASS |
| M-30 | Module | `register_models()` | Verify `register_models(api)` returns model dictionary | Isolated `Flask` + `Api` instance | `register_models(api)` | Pass: Returns `dict` of registered RESTX models. | PASS |
| M-31 | Module | `register_models()` | Verify all 12 expected schema keys exist | Isolated `Flask` + `Api` instance | 12 schema names | Pass: Auth, VM, Volume, Firewall, Quota models all present. | PASS |
| M-32 | Module | `register_models()` | Verify `VMRequest` model defines `hostname` field | Isolated `Flask` + `Api` instance | `models["vm_request"]` | Pass: `"hostname"` field present in schema. | PASS |
| M-33 | Module | `register_models()` | Verify `FirewallRuleRequest` defines `cidr_block` field | Isolated `Flask` + `Api` instance | `models["firewall_rule_request"]` | Pass: `"cidr_block"` field present in schema. | PASS |

---

## 2. Class & Method-Level Tests (`tests/test_classes_methods.py` — 129 Tests)

### 2.1 `QuotaManager` (10 Tests)

| Test ID | Categorization | Target Unit / Endpoint | Test Description | Preconditions & Mocks | Input Data | Expected & Possible Test Outcomes (Pass + Error Scenarios) | Status |
|---------|---------------|----------------------|-----------------|----------------------|-----------|-------------------------------------------------------------|---------------|
| CM-01 | Class-Method | `QuotaManager.get_usage()` | Empty department defaults to zero usage | Fresh `QuotaManager()` | `"IT-001"` | Pass: `{"vcpu": 0, "ram_gb": 0, "storage_gb": 0}`. Error: `ValueError` if invalid code. | PASS |
| CM-02 | Class-Method | `QuotaManager.check_quota()` | Usage check within department limits | Fresh `QuotaManager()` | `IT-001`, `{4, 8, 100}` | Pass: `within_limits=True`, `vcpu=4`. | PASS |
| CM-03 | Class-Method | `QuotaManager.check_quota()` | Usage check exceeding department limits | Fresh `QuotaManager()` | `IT-001`, `{200, 8, 100}` | Pass/Limit check: `within_limits=False` (`200 > 128`). | PASS |
| CM-04 | Class-Method | `QuotaManager.reserve()` | Successful quota reservation updates usage | Fresh `QuotaManager()` | `IT-001`, `{4, 8, 100}` | Pass: `within_limits=True`; `get_usage()["vcpu"] == 4`. | PASS |
| CM-05 | Class-Method | `QuotaManager.reserve()` | Exceeding quota raises `QuotaExceededError`/`PermissionError` | Fresh `QuotaManager()` | `IT-001`, `{200, 8, 100}` | Error: Raises `PermissionError` / `QuotaExceededError` matching `"Quota exceeded"`. | PASS |
| CM-06 | Class-Method | `QuotaManager.release()` | Releasing resources decrements department usage | Reserved `{10, 20, 500}` | Release `{4, 8, 100}` | Pass: Usage drops to `vcpu=6`, `ram_gb=12`. | PASS |
| CM-07 | Class-Method | `QuotaManager.release()` | Over-releasing floors usage at 0 (never negative) | Reserved `{2, 4, 50}` | Release `{10, 10, 100}` | Pass: Usage floored at `0`. | PASS |
| CM-08 | Class-Method | `QuotaManager.reserve()` | Invalid department code rejected | Fresh `QuotaManager()` | `"INVALID"`, `{1, 1, 1}` | Error: Raises `ValueError`. | PASS |
| CM-09 | Class-Method | `QuotaManager.check_quota()` | Invalid department code rejected in `check_quota` | Fresh `QuotaManager()` | `"BAD!!!"`, `{1, 1, 1}` | Error: Raises `ValueError`. | PASS |
| CM-10 | Class-Method | `QuotaManager.__init__()` | Dependency injection stores backend client | `MagicMock()` backend | `QuotaManager(backend=mock)` | Pass: `qm._backend is mock_backend`. | PASS |

### 2.2 `ComputeProvisioningService` (22 Tests)

| Test ID | Categorization | Target Unit / Endpoint | Test Description | Preconditions & Mocks | Input Data | Expected & Possible Test Outcomes (Pass + Error Scenarios) | Status |
|---------|---------------|----------------------|-----------------|----------------------|-----------|-------------------------------------------------------------|---------------|
| CM-11 | Class-Method | `ComputeProvisioningService.create_vm()` | Provision valid VM returns running state | Fresh service + `QuotaManager` | `"web-server-01"`, 4, 8, `"ubuntu-22.04"`, `"IT-001"`, `admin` | Pass: Returns VM dict with `status="running"`. | PASS |
| CM-12 | Class-Method | `ComputeProvisioningService.create_vm()` | Invalid hostname rejected | Fresh service | `"a"`, 4, 8, `"ubuntu"`, `"IT-001"` | Error: Raises `ValueError`. | PASS |
| CM-13 | Class-Method | `ComputeProvisioningService.create_vm()` | vCPU count out of range (0) rejected | Fresh service | `vcpus=0` | Error: Raises `ValueError` (`"vCPUs must be"`). | PASS |
| CM-14 | Class-Method | `ComputeProvisioningService.create_vm()` | RAM GB out of range (300) rejected | Fresh service | `ram_gb=300` | Error: Raises `ValueError` (`"RAM must be"`). | PASS |
| CM-15 | Class-Method | `ComputeProvisioningService.create_vm()` | Viewer role blocked from creating VM | Fresh service | `role="viewer"` | Error: Raises `PermissionError`. | PASS |
| CM-16 | Class-Method | `ComputeProvisioningService.create_vm()` | Quota exceeded on 3rd 64-vCPU VM | Two 64-vCPU VMs already created | 3rd VM with 64 vCPU, 256 GB RAM | Error: Raises `PermissionError` / `QuotaExceededError`. | PASS |
| CM-17 | Class-Method | `ComputeProvisioningService.get_vm()` | Retrieve existing VM by ID | Created VM `"get-test-vm"` | `vm_id`, `role="viewer"` | Pass: Returns VM dict matching hostname. | PASS |
| CM-18 | Class-Method | `ComputeProvisioningService.get_vm()` | Missing VM ID raises `KeyError` | Empty VM store | `"vm-nonexistent"` | Error: Raises `KeyError` (`"not found"`). | PASS |
| CM-19 | Class-Method | `ComputeProvisioningService.resize_vm()` | Resize stopped VM updates vCPU/RAM | Created & stopped VM | `vcpus=4`, `ram_gb=8`, `operator` | Pass: VM updated to `vcpus=4, ram_gb=8`. | PASS |
| CM-20 | Class-Method | `ComputeProvisioningService.resize_vm()` | Resizing running VM raises `RuntimeError` | Running VM | `vcpus=4, ram_gb=8` | Error: Raises `RuntimeError` (`"stopped"`). | PASS |
| CM-21 | Class-Method | `ComputeProvisioningService.resize_vm()` | Invalid vCPUs on resize rejected | Stopped VM | `vcpus=100` | Error: Raises `ValueError` (`"vCPUs"`). | PASS |
| CM-22 | Class-Method | `ComputeProvisioningService.resize_vm()` | Invalid RAM on resize rejected | Stopped VM | `ram_gb=999` | Error: Raises `ValueError` (`"RAM"`). | PASS |
| CM-23 | Class-Method | `ComputeProvisioningService.action_vm()` | Stop running VM | Running VM | `action="stop"` | Pass: `status == "stopped"`. | PASS |
| CM-24 | Class-Method | `ComputeProvisioningService.action_vm()` | Start stopped VM | Stopped VM | `action="start"` | Pass: `status == "running"`. | PASS |
| CM-25 | Class-Method | `ComputeProvisioningService.action_vm()` | Terminate VM & release quota | Running VM | `action="terminate"` | Pass: `status == "terminated"`. | PASS |
| CM-26 | Class-Method | `ComputeProvisioningService.action_vm()` | Starting terminated VM fails | Terminated VM | `action="start"` | Error: Raises `RuntimeError` (`"terminated"`). | PASS |
| CM-27 | Class-Method | `ComputeProvisioningService.action_vm()` | Stopping terminated VM fails | Terminated VM | `action="stop"` | Error: Raises `RuntimeError` (`"terminated"`). | PASS |
| CM-28 | Class-Method | `ComputeProvisioningService.action_vm()` | Unknown action rejected | Running VM | `action="reboot"` | Error: Raises `ValueError` (`"Invalid action"`). | PASS |
| CM-29 | Class-Method | `ComputeProvisioningService.list_vms()` | List all VMs across departments | 2 VMs (`IT-001`, `IT-002`) | No filter, `viewer` | Pass: Returns list of length 2. | PASS |
| CM-30 | Class-Method | `ComputeProvisioningService.list_vms()` | Filter VMs by department code | 2 VMs (`IT-001`, `MOD-12345`) | `department_code="IT-001"` | Pass: Returns list of length 1. | PASS |
| CM-31 | Class-Method | `ComputeProvisioningService.create_vm()` | Injected hypervisor callback invoked | `MagicMock()` backend | `"backend-vm"`, 2, 4, `"IT-001"` | Pass: `mock_backend.assert_called_once_with("create_vm", hostname="backend-vm")`. | PASS |
| CM-32 | Class-Method | `ComputeProvisioningService.resize_vm()` | Viewer role blocked from resizing VM | Stopped VM | `role="viewer"` | Error: Raises `PermissionError`. | PASS |

### 2.3 `VolumeStorageService` (17 Tests)

| Test ID | Categorization | Target Unit / Endpoint | Test Description | Preconditions & Mocks | Input Data | Expected & Possible Test Outcomes (Pass + Error Scenarios) | Status |
|---------|---------------|----------------------|-----------------|----------------------|-----------|-------------------------------------------------------------|---------------|
| CM-33 | Class-Method | `VolumeStorageService.create_volume()` | Create SSD volume successfully | Fresh `VolumeStorageService` | `"data-vol"`, 100, `"ssd"`, `"IT-001"` | Pass: `status == "available"`, `size_gb == 100`. | PASS |
| CM-34 | Class-Method | `VolumeStorageService.create_volume()` | Zero size rejected | Fresh service | `size_gb=0` | Error: Raises `ValueError` (`"Volume size"`). | PASS |
| CM-35 | Class-Method | `VolumeStorageService.create_volume()` | Unsupported type (`nvme`) rejected | Fresh service | `volume_type="nvme"` | Error: Raises `ValueError` (`"volume_type"`). | PASS |
| CM-36 | Class-Method | `VolumeStorageService.create_volume()` | Viewer role blocked | Fresh service | `role="viewer"` | Error: Raises `PermissionError`. | PASS |
| CM-37 | Class-Method | `VolumeStorageService.get_volume()` | Retrieve existing volume | Volume `"get-vol"` created | `volume_id`, `viewer` | Pass: Returns dict with `name == "get-vol"`. | PASS |
| CM-38 | Class-Method | `VolumeStorageService.get_volume()` | Missing volume raises `KeyError` | Empty volume store | `"vol-nonexistent"` | Error: Raises `KeyError` (`"not found"`). | PASS |
| CM-39 | Class-Method | `VolumeStorageService.attach_volume()` | Attach available volume to VM | Available volume | `vol_id`, `"vm-123"`, `operator` | Pass: `status == "in-use"`, `attached_to == "vm-123"`. | PASS |
| CM-40 | Class-Method | `VolumeStorageService.attach_volume()` | Double-attach raises `RuntimeError` | Volume already attached | `vol_id`, `"vm-456"` | Error: Raises `RuntimeError` (`"not available"`). | PASS |
| CM-41 | Class-Method | `VolumeStorageService.detach_volume()` | Detach in-use volume | Attached volume | `vol_id`, `operator` | Pass: `status == "available"`, `attached_to is None`. | PASS |
| CM-42 | Class-Method | `VolumeStorageService.detach_volume()` | Detaching unattached volume fails | Available volume | `vol_id`, `operator` | Error: Raises `RuntimeError` (`"not attached"`). | PASS |
| CM-43 | Class-Method | `VolumeStorageService.delete_volume()` | Delete available volume & release quota | Available volume | `vol_id`, `"IT-001"`, `admin` | Pass: `status == "deleted"`. | PASS |
| CM-44 | Class-Method | `VolumeStorageService.delete_volume()` | Deleting attached volume blocked | In-use volume | `vol_id`, `"IT-001"`, `admin` | Error: Raises `RuntimeError` (`"detach first"`). | PASS |
| CM-45 | Class-Method | `VolumeStorageService.delete_volume()` | Viewer blocked from deleting volume | Available volume | `role="viewer"` | Error: Raises `PermissionError`. | PASS |
| CM-46 | Class-Method | `VolumeStorageService.list_volumes()` | List all volumes | 2 volumes (`IT-001`, `IT-002`) | No filter, `viewer` | Pass: Returns 2 volumes. | PASS |
| CM-47 | Class-Method | `VolumeStorageService.list_volumes()` | Filter volumes by department | 2 volumes (`IT-001`, `MOD-12345`) | `department_code="IT-001"` | Pass: Returns 1 volume. | PASS |
| CM-48 | Class-Method | `VolumeStorageService.create_volume()` | Create large quota-safe volume (10000 GB) | Fresh service | `size_gb=10000`, `"ssd"` | Pass: Volume created with `size_gb=10000`. | PASS |
| CM-49 | Class-Method | `VolumeStorageService.create_volume()` | Size above 16384 GB rejected | Fresh service | `size_gb=16385` | Error: Raises `ValueError`. | PASS |

### 2.4 `NetworkSecurityService` (13 Tests)

| Test ID | Categorization | Target Unit / Endpoint | Test Description | Preconditions & Mocks | Input Data | Expected & Possible Test Outcomes (Pass + Error Scenarios) | Status |
|---------|---------------|----------------------|-----------------|----------------------|-----------|-------------------------------------------------------------|---------------|
| CM-50 | Class-Method | `NetworkSecurityService.add_rule()` | Add valid ingress TCP rule | Fresh service | `ingress, tcp, 443, 10.0.0.0/8, allow, IT-001` | Pass: Rule stored with `direction="ingress"`. | PASS |
| CM-51 | Class-Method | `NetworkSecurityService.add_rule()` | Invalid direction rejected | Fresh service | `direction="inbound"` | Error: Raises `ValueError` (`"direction"`). | PASS |
| CM-52 | Class-Method | `NetworkSecurityService.add_rule()` | Invalid protocol rejected | Fresh service | `protocol="ftp"` | Error: Raises `ValueError` (`"protocol"`). | PASS |
| CM-53 | Class-Method | `NetworkSecurityService.add_rule()` | Invalid action rejected | Fresh service | `action="block"` | Error: Raises `ValueError` (`"action"`). | PASS |
| CM-54 | Class-Method | `NetworkSecurityService.add_rule()` | Malformed CIDR rejected | Fresh service | `cidr_block="not-a-cidr"` | Error: Raises `ValueError`. | PASS |
| CM-55 | Class-Method | `NetworkSecurityService.add_rule()` | Viewer blocked from adding rule | Fresh service | `role="viewer"` | Error: Raises `PermissionError`. | PASS |
| CM-56 | Class-Method | `NetworkSecurityService.remove_rule()` | Remove existing firewall rule | Rule added | `rule_id`, `admin` | Pass: Returns popped rule dict. | PASS |
| CM-57 | Class-Method | `NetworkSecurityService.remove_rule()` | Missing rule raises `KeyError` | Empty rule store | `"rule-nonexistent"` | Error: Raises `KeyError` (`"not found"`). | PASS |
| CM-58 | Class-Method | `NetworkSecurityService.remove_rule()` | Viewer blocked from removing rule | Rule added | `role="viewer"` | Error: Raises `PermissionError`. | PASS |
| CM-59 | Class-Method | `NetworkSecurityService.list_rules()` | List all firewall rules | 2 rules (`IT-001`, `IT-002`) | No filter, `viewer` | Pass: Returns 2 rules. | PASS |
| CM-60 | Class-Method | `NetworkSecurityService.list_rules()` | Filter rules by department | 2 rules (`IT-001`, `MOD-12345`) | `department_code="IT-001"` | Pass: Returns 1 rule. | PASS |
| CM-61 | Class-Method | `NetworkSecurityService.add_rule()` | Add egress deny rule | Fresh service | `egress, tcp, 25, 0.0.0.0/0, deny` | Pass: `action == "deny"`, `direction == "egress"`. | PASS |
| CM-62 | Class-Method | `NetworkSecurityService.add_rule()` | Add ICMP allow rule | Fresh service | `ingress, icmp, 0, 192.168.0.0/16` | Pass: `protocol == "icmp"`. | PASS |

### 2.5 HTTP Endpoints — Compute, Storage, Network, Quota (31 Tests)

| Test ID | Categorization | Target Unit / Endpoint | Test Description | Preconditions & Mocks | Input Data | Expected & Possible Test Outcomes (Pass + Error Scenarios) | Status |
|---------|---------------|----------------------|-----------------|----------------------|-----------|-------------------------------------------------------------|---------------|
| CM-63 | Class-Method | `VMListResource.get` | List VMs HTTP 200 | `client`, `X-Role: admin` | GET `/api/v1/compute/vms` | Pass: `200`. | PASS |
| CM-64 | Class-Method | `VMListResource.post` | Create VM HTTP 201 | `client`, `X-Role: admin` | Valid VM JSON payload | Pass: `201`, hostname `"api-vm-one"`. | PASS |
| CM-65 | Class-Method | `VMListResource.post` | Create VM bad hostname HTTP 400 | `client`, `X-Role: admin` | `hostname="x"` | Error: `400`. | PASS |
| CM-66 | Class-Method | `VMListResource.post` | Create VM forbidden HTTP 403 | `client`, `X-Role: viewer` | Valid VM JSON | Error: `403`. | PASS |
| CM-67 | Class-Method | `VMResource.get` | Get missing VM HTTP 404 | `client`, `X-Role: admin` | `vm-nonexistent` | Error: `404`. | PASS |
| CM-68 | Class-Method | `VMResource.put` | Resize missing VM HTTP 404 | `client`, `X-Role: admin` | `vm-nonexistent`, `{4, 8}` | Error: `404`. | PASS |
| CM-69 | Class-Method | `VMResource.delete` | Delete missing VM HTTP 404 | `client`, `X-Role: admin` | `vm-nonexistent` | Error: `404`. | PASS |
| CM-70 | Class-Method | `VMActionResource.post` | Action on missing VM HTTP 404 | `client`, `X-Role: admin` | `{"action": "start"}` | Error: `404`. | PASS |
| CM-71 | Class-Method | `VMActionResource.post` | Action by viewer HTTP 403 | `client`, `X-Role: viewer` | `{"action": "start"}` | Error: `403`. | PASS |
| CM-72 | Class-Method | `VMListResource.get` | Auditor allowed read HTTP 200 | `client`, `X-Role: auditor` | GET `/api/v1/compute/vms` | Pass: `200`. | PASS |
| CM-73 | Class-Method | `VMResource.get` | Default viewer role on GET VM | `client`, no header | GET `/api/v1/compute/vms/vm-123` | Pass/Not found: `200` or `404`. | PASS |
| CM-74 | Class-Method | `VMResource.delete` | Viewer delete blocked HTTP 403 | `client`, `X-Role: viewer` | DELETE `/api/v1/compute/vms/vm-123` | Error: `403`. | PASS |
| CM-75 | Class-Method | `VolumeListResource.get` | List volumes HTTP 200 | `client`, `X-Role: admin` | GET `/api/v1/storage/volumes` | Pass: `200`. | PASS |
| CM-76 | Class-Method | `VolumeListResource.post` | Create volume HTTP 201 | `client`, `X-Role: admin` | Valid volume JSON | Pass: `201`. | PASS |
| CM-77 | Class-Method | `VolumeListResource.post` | Bad volume type HTTP 400 | `client`, `X-Role: admin` | `volume_type="flash"` | Error: `400`. | PASS |
| CM-78 | Class-Method | `VolumeListResource.post` | Viewer create volume HTTP 403 | `client`, `X-Role: viewer` | Valid volume JSON | Error: `403`. | PASS |
| CM-79 | Class-Method | `VolumeResource.get` | Missing volume HTTP 404 | `client`, `X-Role: admin` | `vol-nonexistent` | Error: `404`. | PASS |
| CM-80 | Class-Method | `VolumeResource.delete` | Delete missing volume HTTP 404 | `client`, `X-Role: admin` | `vol-nonexistent` | Error: `404`. | PASS |
| CM-81 | Class-Method | `VolumeAttachResource.post` | Attach missing volume HTTP 404 | `client`, `X-Role: admin` | `vol-nonexistent` | Error: `404`. | PASS |
| CM-82 | Class-Method | `VolumeDetachResource.post` | Detach missing volume HTTP 404 | `client`, `X-Role: admin` | `vol-nonexistent` | Error: `404`. | PASS |
| CM-83 | Class-Method | `VolumeListResource.get` | Auditor list volumes HTTP 200 | `client`, `X-Role: auditor` | GET `/api/v1/storage/volumes` | Pass: `200`. | PASS |
| CM-84 | Class-Method | `VolumeAttachResource.post` | Viewer attach blocked HTTP 403 | `client`, `X-Role: viewer` | `{"vm_id": "vm-123"}` | Error: `403`. | PASS |
| CM-85 | Class-Method | `VolumeDetachResource.post` | Viewer detach blocked HTTP 403 | `client`, `X-Role: viewer` | `{}` | Error: `403`. | PASS |
| CM-86 | Class-Method | `FirewallRuleListResource.get` | List rules HTTP 200 | `client`, `X-Role: admin` | GET `/api/v1/network/rules` | Pass: `200`. | PASS |
| CM-87 | Class-Method | `FirewallRuleListResource.post` | Create rule HTTP 201 | `client`, `X-Role: admin` | Valid rule JSON | Pass: `201`. | PASS |
| CM-88 | Class-Method | `FirewallRuleListResource.post` | Invalid CIDR HTTP 400 | `client`, `X-Role: admin` | `cidr_block="bad-cidr"` | Error: `400`. | PASS |
| CM-89 | Class-Method | `FirewallRuleListResource.post` | Viewer add rule HTTP 403 | `client`, `X-Role: viewer` | Valid rule JSON | Error: `403`. | PASS |
| CM-90 | Class-Method | `FirewallRuleResource.delete` | Delete missing rule HTTP 404 | `client`, `X-Role: admin` | `rule-nonexistent` | Error: `404`. | PASS |
| CM-91 | Class-Method | `FirewallRuleResource.delete` | Viewer delete rule HTTP 403 | `client`, `X-Role: viewer` | `rule-123` | Error: `403`. | PASS |
| CM-92 | Class-Method | `QuotaResource.get` | Get quota for valid department | `client` | `IT-001` | Pass: `200`, JSON contains `"vcpu_limit"`. | PASS |
| CM-93 | Class-Method | `QuotaResource.get` | Invalid department code HTTP 400 | `client` | `INVALID!!!` | Error: `400`. | PASS |

### 2.6 Integration Lifecycle Flows (13 Tests)

| Test ID | Categorization | Target Unit / Endpoint | Test Description | Preconditions & Mocks | Input Data | Expected & Possible Test Outcomes (Pass + Error Scenarios) | Status |
|---------|---------------|----------------------|-----------------|----------------------|-----------|-------------------------------------------------------------|---------------|
| CM-94 | Class-Method | Compute endpoints | Full VM lifecycle: Create→Get→Stop→Resize→Start→Terminate | `client`, `admin` & `operator` | `"lifecycle-vm"`, `IT-001` | Pass: `201`, `200`, `200`, `200` (`vcpus=4`), `200`, `200`. | PASS |
| CM-95 | Class-Method | Storage endpoints | Full Volume lifecycle: Create→Get→Attach→Detach→Delete | `client`, `admin` & `operator` | `"lifecycle-vol"`, `IT-001` | Pass: `201`, `200`, `200`, `200`, `200`. | PASS |
| CM-96 | Class-Method | Network endpoints | Full Firewall Rule lifecycle: Create→List→Delete | `client`, `admin` | `IT-001` rule | Pass: `201`, `200`, `200`. | PASS |
| CM-97 | Class-Method | `VMResource.put` | Resizing running VM returns HTTP 409 | Running VM created | PUT resize | Error: `409 Conflict`. | PASS |
| CM-98 | Class-Method | `VMActionResource.post` | Invalid action via HTTP returns 400 | Running VM created | `{"action": "reboot"}` | Error: `400 Bad Request`. | PASS |
| CM-99 | Class-Method | `VMActionResource.post` | Starting terminated VM returns 409 | Terminated VM | `{"action": "start"}` | Error: `409 Conflict`. | PASS |
| CM-100 | Class-Method | `VolumeResource.delete` | Deleting attached volume returns 409 | Attached volume | DELETE | Error: `409 Conflict`. | PASS |
| CM-101 | Class-Method | `VolumeAttachResource.post` | Attaching in-use volume returns 409 | Attached volume | POST attach | Error: `409 Conflict`. | PASS |
| CM-102 | Class-Method | `VolumeDetachResource.post` | Detaching available volume returns 409 | Available volume | POST detach | Error: `409 Conflict`. | PASS |
| CM-103 | Class-Method | `VMListResource.get` | List VMs filtered by `?department_code=` | `client`, `admin` | `?department_code=IT-001` | Pass: `200`. | PASS |
| CM-104 | Class-Method | `VolumeListResource.get` | List volumes filtered by `?department_code=` | `client`, `admin` | `?department_code=IT-001` | Pass: `200`. | PASS |
| CM-105 | Class-Method | `FirewallRuleListResource.get` | List rules filtered by `?department_code=` | `client`, `admin` | `?department_code=IT-001` | Pass: `200`. | PASS |
| CM-106 | Class-Method | `VolumeResource.delete` | Viewer deleting existing volume returns 403 | Existing volume | `X-Role: viewer` | Error: `403 Forbidden`. | PASS |

### 2.7 `AuthTokenService`, Boundary Limits, Upstream Failures (502) & Mocked Resource Classes (23 Tests)

| Test ID | Categorization | Target Unit / Endpoint | Test Description | Preconditions & Mocks | Input Data | Expected & Possible Test Outcomes (Pass + Error Scenarios) | Status |
|---------|---------------|----------------------|-----------------|----------------------|-----------|-------------------------------------------------------------|---------------|
| CM-107 | Class-Method | `AuthTokenService.issue_token()` | Issue Bearer token for valid credentials | Fresh `AuthTokenService` | `"nic-admin"`, `"admin@cloud2026"`, `"IT-001"` | Pass: Bearer token, `role="admin"`, `expires_in=3600`. | PASS |
| CM-108 | Class-Method | `AuthTokenService.validate_token()` | Validate active token returns identity | Token issued | Active token string | Pass: `role="operator"`, `department_code="MOD-12345"`. | PASS |
| CM-109 | Class-Method | `AuthTokenService.issue_token()` | Wrong password raises `AuthenticationError` | Fresh `AuthTokenService` | `"nic-admin"`, `"wrong-password"` | Error: `AuthenticationError` (HTTP 401). | PASS |
| CM-110 | Class-Method | `AuthTokenService.issue_token()` | Empty username/password raises `ValueError` | Fresh `AuthTokenService` | `""`, `""`, `"IT-001"` | Error: `ValueError` (`"required"`). | PASS |
| CM-111 | Class-Method | `AuthTokenService.validate_token()` | Unknown token raises `AuthenticationError` | Fresh `AuthTokenService` | `"bad-token-xyz"` | Error: `AuthenticationError` (`"Invalid or expired"`). | PASS |
| CM-112 | Class-Method | `AuthTokenService.issue_token()` | Injected IDP backend returns external token | `MagicMock()` backend | `"user"`, `"pass"`, `"IT-001"` | Pass: Returns backend dict; `backend.assert_called_once()`. | PASS |
| CM-113 | Class-Method | `AuthTokenService.issue_token()` | Backend `AuthenticationError` propagates | `MagicMock(side_effect=AuthenticationError)` | `"user"`, `"pass"`, `"IT-001"` | Error: `AuthenticationError` propagated (HTTP 401). | PASS |
| CM-114 | Class-Method | `AuthTokenService.issue_token()` | Backend connection error maps to `UpstreamHypervisorError` | `MagicMock(side_effect=ConnectionError)` | `"user"`, `"pass"`, `"IT-001"` | Error: `UpstreamHypervisorError` (HTTP 502). | PASS |
| CM-115 | Class-Method | `QuotaManager.reserve()` | Exact upper boundary (128/512/10240) succeeds; +1 fails | Fresh `QuotaManager` | `{128, 512, 10240}` then `{1, 0, 0}` | Pass at boundary; `QuotaExceededError` on overflow. | PASS |
| CM-116 | Class-Method | `QuotaManager.get_usage()` | Remote backend dict, None fallback, and TimeoutError | `MagicMock` backends | `"IT-001"` | Pass for dict/None; `UpstreamHypervisorError` on timeout. | PASS |
| CM-117 | Class-Method | `ComputeProvisioningService.create_vm()` | Min (1/1) & max (64/256) vCPU/RAM boundaries | Fresh `QuotaManager` | `(1,1)` and `(64,256)` | Pass: Both boundary VMs provisioned. | PASS |
| CM-118 | Class-Method | `ComputeProvisioningService.create_vm()` | Hypervisor failure rolls back reserved quota | `MagicMock(side_effect=ConnectionError)` | 8 vCPU, 16 GB RAM | Error: `UpstreamHypervisorError`; usage rolled back to 0. | PASS |
| CM-119 | Class-Method | `ComputeProvisioningService.resize_vm()` | Resize quota overflow restores previous quota | 3 VMs totaling 120 vCPU | Resize 8→64 vCPU | Error: `QuotaExceededError`; usage restored to 120/480. | PASS |
| CM-120 | Class-Method | `ComputeProvisioningService.resize_vm()` | Hypervisor resize timeout restores previous quota | `MagicMock` switching to `TimeoutError` | Resize 4→16 vCPU | Error: `UpstreamHypervisorError`; usage stays 4 vCPU. | PASS |
| CM-121 | Class-Method | `ComputeProvisioningService.action_vm()` | Hypervisor unreachable during stop raises 502 error | `MagicMock` switching to `RuntimeError` | `action="stop"` | Error: `UpstreamHypervisorError`. | PASS |
| CM-122 | Class-Method | `VolumeStorageService.create_volume()` | Volume size boundaries (1 & 16384) and SAN failure rollback | Mock `QuotaManager`; `ConnectionError` backend | 1 GB, 16384 GB; 200 GB fail | Pass at bounds; storage usage rolled back to 0 on error. | PASS |
| CM-123 | Class-Method | `NetworkSecurityService.add_rule()` | SDN controller offline maps to `UpstreamHypervisorError` | `MagicMock(side_effect=ConnectionError)` | Valid firewall rule | Error: `UpstreamHypervisorError`. | PASS |
| CM-124 | Class-Method | `AuthTokenResource.post` | Mocked `AuthTokenResource` HTTP 200/401/400/502 | `mocker.patch("app.resources._auth_svc")` | Valid, bad auth, bad dept, IDP down | Pass: `200`; Errors: `401`, `400`, `502`. | PASS |
| CM-125 | Class-Method | `_get_role()` / Bearer Auth | Bearer scheme validation & token auth (401 & 200) | `mocker.patch` `_auth_svc`, `_compute_svc` | `Basic`, `Bearer dead`, `Bearer valid` | Error: `401` on bad scheme/token; Pass: `200` on valid token. | PASS |
| CM-126 | Class-Method | `VMListResource` (mocked) | Mocked `get`/`post` covering 200, 201, 409, 502 | `mocker.patch("app.resources._compute_svc")` | GET/POST payloads + mocked errors | Pass: `200`/`201`; Quota/Hypervisor errors: `409`/`502`. | PASS |
| CM-127 | Class-Method | `VMResource`, `VMActionResource` (mocked) | Mocked `get`/`put`/`delete`/`post` (200, 409, 502) | `mocker.patch("app.resources._compute_svc")` | GET/PUT/DELETE/POST `/vms/<id>` | Pass: `200`; Errors: `409`, `502`. | PASS |
| CM-128 | Class-Method | `Volume*Resource` (mocked) | Mocked list, create, get, attach, detach, delete (200/201/409/502) | `mocker.patch("app.resources._volume_svc")` | Storage endpoints + mocked errors | Pass: `200`/`201`; Errors: `409`, `502`. | PASS |
| CM-129 | Class-Method | `FirewallRule*Resource`, `QuotaResource` (mocked) | Mocked network & quota endpoints (200, 502) | `mocker.patch` `_network_svc`, `_quota_mgr` | GET/POST/DELETE network + GET quota | Pass: `200`; Upstream errors: `502`. | PASS |

---

## 3. Function-Level Tests (`tests/test_functions.py` — 91 Tests)

### 3.1 `validate_vm_hostname()` (17 Tests)

| Test ID | Categorization | Target Unit | Test Description | Preconditions & Mocks | Input Data | Expected & Possible Test Outcomes (Pass + Error Scenarios) | Status |
|---------|---------------|------------|-----------------|----------------------|-----------|-------------------------------------------------------------|---------------|
| F-01 | Function | `validate_vm_hostname()` | Valid standard hostname | None | `"web-server-01"` | Pass: `"web-server-01"`. | PASS |
| F-02 | Function | `validate_vm_hostname()` | Valid short hostname with digits | None | `"db-01"` | Pass: `"db-01"`. | PASS |
| F-03 | Function | `validate_vm_hostname()` | Valid multi-segment hostname | None | `"my-long-hostname-for-testing"` | Pass: `"my-long-hostname-for-testing"`. | PASS |
| F-04 | Function | `validate_vm_hostname()` | Uppercase normalized to lowercase | None | `"ABC-DEF-123"` | Pass: `"abc-def-123"`. | PASS |
| F-05 | Function | `validate_vm_hostname()` | Leading/trailing whitespace stripped | None | `"  web-host  "` | Pass: `"web-host"`. | PASS |
| F-06 | Function | `validate_vm_hostname()` | Upper length boundary (63 chars) | None | `"a" * 63` | Pass: Returns 63-char string. | PASS |
| F-07 | Function | `validate_vm_hostname()` | Lower length boundary (3 chars) | None | `"abc"` | Pass: Returns `"abc"`. | PASS |
| F-08 | Function | `validate_vm_hostname()` | Below min length (2 chars) rejected | None | `"ab"` | Error: `ValueError` (`"3-63 characters"`). | PASS |
| F-09 | Function | `validate_vm_hostname()` | Above max length (64 chars) rejected | None | `"a" * 64` | Error: `ValueError` (`"3-63 characters"`). | PASS |
| F-10 | Function | `validate_vm_hostname()` | Leading hyphen rejected | None | `"-invalid"` | Error: `ValueError` (`"start/end with alphanumeric"`). | PASS |
| F-11 | Function | `validate_vm_hostname()` | Trailing hyphen rejected | None | `"invalid-"` | Error: `ValueError` (`"start/end with alphanumeric"`). | PASS |
| F-12 | Function | `validate_vm_hostname()` | Consecutive hyphens rejected | None | `"no--double"` | Error: `ValueError` (`"consecutive hyphens"`). | PASS |
| F-13 | Function | `validate_vm_hostname()` | Internal space rejected | None | `"bad hostname"` | Error: `ValueError`. | PASS |
| F-14 | Function | `validate_vm_hostname()` | Underscore character rejected | None | `"under_score"` | Error: `ValueError`. | PASS |
| F-15 | Function | `validate_vm_hostname()` | Special character (`!`) rejected | None | `"special!char"` | Error: `ValueError`. | PASS |
| F-16 | Function | `validate_vm_hostname()` | Integer input rejected | None | `12345` | Error: `ValueError` (`"must be a string"`). | PASS |
| F-17 | Function | `validate_vm_hostname()` | `None` input rejected | None | `None` | Error: `ValueError` (`"must be a string"`). | PASS |

### 3.2 `validate_cidr_block()` (16 Tests)

| Test ID | Categorization | Target Unit | Test Description | Preconditions & Mocks | Input Data | Expected & Possible Test Outcomes (Pass + Error Scenarios) | Status |
|---------|---------------|------------|-----------------|----------------------|-----------|-------------------------------------------------------------|---------------|
| F-18 | Function | `validate_cidr_block()` | Valid private Class A CIDR | None | `"10.0.0.0/8"` | Pass: `True`. | PASS |
| F-19 | Function | `validate_cidr_block()` | Valid Class C subnet CIDR | None | `"192.168.1.0/24"` | Pass: `True`. | PASS |
| F-20 | Function | `validate_cidr_block()` | Valid RFC1918 /12 CIDR | None | `"172.16.0.0/12"` | Pass: `True`. | PASS |
| F-21 | Function | `validate_cidr_block()` | Lower boundary CIDR (`0.0.0.0/0`) | None | `"0.0.0.0/0"` | Pass: `True`. | PASS |
| F-22 | Function | `validate_cidr_block()` | Upper boundary CIDR (`255.255.255.255/32`) | None | `"255.255.255.255/32"` | Pass: `True`. | PASS |
| F-23 | Function | `validate_cidr_block()` | Valid CIDR with outer whitespace | None | `"  10.0.0.0/8  "` | Pass: `True`. | PASS |
| F-24 | Function | `validate_cidr_block()` | Non-IP text rejected | None | `"not-a-cidr"` | Error: `ValueError` (`"Invalid CIDR format"`). | PASS |
| F-25 | Function | `validate_cidr_block()` | Missing 4th octet rejected | None | `"10.0.0/8"` | Error: `ValueError` (`"Invalid CIDR format"`). | PASS |
| F-26 | Function | `validate_cidr_block()` | Missing `/prefix` rejected | None | `"10.0.0.0"` | Error: `ValueError` (`"Invalid CIDR format"`). | PASS |
| F-27 | Function | `validate_cidr_block()` | Empty prefix after slash rejected | None | `"10.0.0.0/"` | Error: `ValueError` (`"Invalid CIDR format"`). | PASS |
| F-28 | Function | `validate_cidr_block()` | Prefix > 32 rejected | None | `"10.0.0.0/33"` | Error: `ValueError` (`"Invalid prefix length"`). | PASS |
| F-29 | Function | `validate_cidr_block()` | First octet > 255 rejected | None | `"256.0.0.0/8"` | Error: `ValueError` (`"Invalid octet"`). | PASS |
| F-30 | Function | `validate_cidr_block()` | Last octet 999 rejected | None | `"10.0.0.999/24"` | Error: `ValueError` (`"Invalid octet"`). | PASS |
| F-31 | Function | `validate_cidr_block()` | Negative prefix rejected | None | `"10.0.0.0/-1"` | Error: `ValueError` (`"Invalid CIDR format"`). | PASS |
| F-32 | Function | `validate_cidr_block()` | Empty string rejected | None | `""` | Error: `ValueError` (`"Invalid CIDR format"`). | PASS |
| F-33 | Function | `validate_cidr_block()` | Non-string integer rejected | None | `12345` | Error: `ValueError` (`"must be a string"`). | PASS |

### 3.3 `calculate_resource_quota_usage()` (12 Tests)

| Test ID | Categorization | Target Unit | Test Description | Preconditions & Mocks | Input Data | Expected & Possible Test Outcomes (Pass + Error Scenarios) | Status |
|---------|---------------|------------|-----------------|----------------------|-----------|-------------------------------------------------------------|---------------|
| F-34 | Function | `calculate_resource_quota_usage()` | Zero baseline within limits | None | `{0,0,0} + {4,8,100}` | Pass: `within_limits=True`. | PASS |
| F-35 | Function | `calculate_resource_quota_usage()` | High baseline within limits | None | `{120,500,10000} + {8,12,240}` | Pass: `within_limits=True`. | PASS |
| F-36 | Function | `calculate_resource_quota_usage()` | Exact ceiling boundary (128/512/10240) | None | `{127,511,10239} + {1,1,1}` | Pass: `within_limits=True`. | PASS |
| F-37 | Function | `calculate_resource_quota_usage()` | vCPU exceeds 128 limit | None | `{127,0,0} + {2,0,0}` | Limit check: `within_limits=False`. | PASS |
| F-38 | Function | `calculate_resource_quota_usage()` | RAM exceeds 512 GB limit | None | `{0,510,0} + {0,3,0}` | Limit check: `within_limits=False`. | PASS |
| F-39 | Function | `calculate_resource_quota_usage()` | Storage exceeds 10240 GB limit | None | `{0,0,10240} + {0,0,1}` | Limit check: `within_limits=False`. | PASS |
| F-40 | Function | `calculate_resource_quota_usage()` | Returned totals equal sum of dicts | None | `{10,20,500} + {5,10,200}` | Pass: `vcpu=15, ram_gb=30, storage_gb=700`. | PASS |
| F-41 | Function | `calculate_resource_quota_usage()` | Missing required keys rejected | None | `{"vcpu": 0}` | Error: `ValueError` (`"Missing keys"`). | PASS |
| F-42 | Function | `calculate_resource_quota_usage()` | Negative resource value rejected | None | `{"vcpu": -1, ...}` | Error: `ValueError` (`"non-negative"`). | PASS |
| F-43 | Function | `calculate_resource_quota_usage()` | Non-dict `current` rejected | None | `"not a dict"` | Error: `ValueError` (`"must be a dictionary"`). | PASS |
| F-44 | Function | `calculate_resource_quota_usage()` | `None` `requested` rejected | None | `None` | Error: `ValueError` (`"must be a dictionary"`). | PASS |
| F-45 | Function | `calculate_resource_quota_usage()` | Zero requested leaves current unchanged | None | `{10,20,500} + {0,0,0}` | Pass: `vcpu=10, within_limits=True`. | PASS |

### 3.4 `check_rbac_permission()` (27 Tests)

| Test ID | Categorization | Target Unit | Test Description | Preconditions & Mocks | Input Data | Expected & Possible Test Outcomes (Pass + Error Scenarios) | Status |
|---------|---------------|------------|-----------------|----------------------|-----------|-------------------------------------------------------------|---------------|
| F-46 | Function | `check_rbac_permission()` | `admin` permitted for `create` | None | `("admin", "create")` | Pass: Returns `True`. | PASS |
| F-47 | Function | `check_rbac_permission()` | `admin` permitted for `read` | None | `("admin", "read")` | Pass: Returns `True`. | PASS |
| F-48 | Function | `check_rbac_permission()` | `admin` permitted for `update` | None | `("admin", "update")` | Pass: Returns `True`. | PASS |
| F-49 | Function | `check_rbac_permission()` | `admin` permitted for `delete` | None | `("admin", "delete")` | Pass: Returns `True`. | PASS |
| F-50 | Function | `check_rbac_permission()` | `admin` permitted for `audit` | None | `("admin", "audit")` | Pass: Returns `True`. | PASS |
| F-51 | Function | `check_rbac_permission()` | `operator` permitted for `create` | None | `("operator", "create")` | Pass: Returns `True`. | PASS |
| F-52 | Function | `check_rbac_permission()` | `operator` permitted for `read` | None | `("operator", "read")` | Pass: Returns `True`. | PASS |
| F-53 | Function | `check_rbac_permission()` | `operator` permitted for `update` | None | `("operator", "update")` | Pass: Returns `True`. | PASS |
| F-54 | Function | `check_rbac_permission()` | `viewer` permitted for `read` | None | `("viewer", "read")` | Pass: Returns `True`. | PASS |
| F-55 | Function | `check_rbac_permission()` | `auditor` permitted for `read` | None | `("auditor", "read")` | Pass: Returns `True`. | PASS |
| F-56 | Function | `check_rbac_permission()` | `auditor` permitted for `audit` | None | `("auditor", "audit")` | Pass: Returns `True`. | PASS |
| F-57 | Function | `check_rbac_permission()` | Uppercase normalization (`ADMIN`/`CREATE`) | None | `("ADMIN", "CREATE")` | Pass: Returns `True`. | PASS |
| F-58 | Function | `check_rbac_permission()` | Outer whitespace stripping | None | `("  admin  ", "  read  ")` | Pass: Returns `True`. | PASS |
| F-59 | Function | `check_rbac_permission()` | Mixed case normalization (`Admin`/`Read`) | None | `("Admin", "Read")` | Pass: Returns `True`. | PASS |
| F-60 | Function | `check_rbac_permission()` | `viewer` denied `create` | None | `("viewer", "create")` | Error: `PermissionError` (`"does not have"`). | PASS |
| F-61 | Function | `check_rbac_permission()` | `viewer` denied `update` | None | `("viewer", "update")` | Error: `PermissionError` (`"does not have"`). | PASS |
| F-62 | Function | `check_rbac_permission()` | `viewer` denied `delete` | None | `("viewer", "delete")` | Error: `PermissionError` (`"does not have"`). | PASS |
| F-63 | Function | `check_rbac_permission()` | `viewer` denied `audit` | None | `("viewer", "audit")` | Error: `PermissionError` (`"does not have"`). | PASS |
| F-64 | Function | `check_rbac_permission()` | `operator` denied `delete` | None | `("operator", "delete")` | Error: `PermissionError` (`"does not have"`). | PASS |
| F-65 | Function | `check_rbac_permission()` | `operator` denied `audit` | None | `("operator", "audit")` | Error: `PermissionError` (`"does not have"`). | PASS |
| F-66 | Function | `check_rbac_permission()` | `auditor` denied `create` | None | `("auditor", "create")` | Error: `PermissionError` (`"does not have"`). | PASS |
| F-67 | Function | `check_rbac_permission()` | `auditor` denied `update` | None | `("auditor", "update")` | Error: `PermissionError` (`"does not have"`). | PASS |
| F-68 | Function | `check_rbac_permission()` | `auditor` denied `delete` | None | `("auditor", "delete")` | Error: `PermissionError` (`"does not have"`). | PASS |
| F-69 | Function | `check_rbac_permission()` | Unknown role rejected | None | `("superuser", "read")` | Error: `ValueError` (`"Unknown role"`). | PASS |
| F-70 | Function | `check_rbac_permission()` | Unknown action rejected | None | `("admin", "execute")` | Error: `ValueError` (`"Unknown action"`). | PASS |
| F-71 | Function | `check_rbac_permission()` | Non-string role rejected | None | `(123, "read")` | Error: `ValueError` (`"must be strings"`). | PASS |
| F-72 | Function | `check_rbac_permission()` | Non-string action rejected | None | `("admin", None)` | Error: `ValueError` (`"must be strings"`). | PASS |

### 3.5 `normalize_project_code()` (19 Tests)

| Test ID | Categorization | Target Unit | Test Description | Preconditions & Mocks | Input Data | Expected & Possible Test Outcomes (Pass + Error Scenarios) | Status |
|---------|---------------|------------|-----------------|----------------------|-----------|-------------------------------------------------------------|---------------|
| F-73 | Function | `normalize_project_code()` | Standard uppercase code | None | `"IT-001"` | Pass: `"IT-001"`. | PASS |
| F-74 | Function | `normalize_project_code()` | Lowercase prefix uppercased | None | `"mod-12345"` | Pass: `"MOD-12345"`. | PASS |
| F-75 | Function | `normalize_project_code()` | Outer whitespace stripped | None | `"  IT-001  "` | Pass: `"IT-001"`. | PASS |
| F-76 | Function | `normalize_project_code()` | All-lowercase normalized | None | `"it-001"` | Pass: `"IT-001"`. | PASS |
| F-77 | Function | `normalize_project_code()` | Max 8 digits boundary | None | `"ADMIN-99999999"` | Pass: `"ADMIN-99999999"`. | PASS |
| F-78 | Function | `normalize_project_code()` | Min 2 alpha + min 3 digits boundary | None | `"AB-123"` | Pass: `"AB-123"`. | PASS |
| F-79 | Function | `normalize_project_code()` | Max 5 alpha + max 8 digits boundary | None | `"ABCDE-12345678"` | Pass: `"ABCDE-12345678"`. | PASS |
| F-80 | Function | `normalize_project_code()` | Empty string rejected | None | `""` | Error: `ValueError` (`"Invalid project code"`). | PASS |
| F-81 | Function | `normalize_project_code()` | 6 alpha prefix (>5) rejected | None | `"TOOLONG6-001"` | Error: `ValueError`. | PASS |
| F-82 | Function | `normalize_project_code()` | 1 alpha prefix (<2) rejected | None | `"A-001"` | Error: `ValueError`. | PASS |
| F-83 | Function | `normalize_project_code()` | 2 digits (<3) rejected | None | `"IT-01"` | Error: `ValueError`. | PASS |
| F-84 | Function | `normalize_project_code()` | 9 digits (>8) rejected | None | `"IT-123456789"` | Error: `ValueError`. | PASS |
| F-85 | Function | `normalize_project_code()` | Missing hyphen rejected | None | `"IT001"` | Error: `ValueError`. | PASS |
| F-86 | Function | `normalize_project_code()` | Double hyphen rejected | None | `"IT--001"` | Error: `ValueError`. | PASS |
| F-87 | Function | `normalize_project_code()` | Numeric prefix rejected | None | `"123-456"` | Error: `ValueError`. | PASS |
| F-88 | Function | `normalize_project_code()` | Leading hyphen rejected | None | `"-IT-001"` | Error: `ValueError`. | PASS |
| F-89 | Function | `normalize_project_code()` | Extra trailing segment rejected | None | `"IT-001-X"` | Error: `ValueError`. | PASS |
| F-90 | Function | `normalize_project_code()` | Integer input rejected | None | `12345` | Error: `ValueError` (`"must be a string"`). | PASS |
| F-91 | Function | `normalize_project_code()` | `None` input rejected | None | `None` | Error: `ValueError` (`"must be a string"`). | PASS |

---

## 4. Stateful & Stateless Property-Based Fuzzing Tests (`tests/test_property_fuzzing.py` — 6 Tests)

| Test ID | Categorization | Target Unit / Endpoint | Test Description | Preconditions & Mocks | Input Data | Expected & Possible Test Outcomes (Pass + Error Scenarios) | Status |
|---------|---------------|----------------------|-----------------|----------------------|-----------|-------------------------------------------------------------|---------------|
| PF-01 | Property-Stateful | `CloudPortalStateMachine` (`TestCloudPortalStatefulFuzzing`) | Randomized multi-step VM, volume & firewall sequences with random hypervisor/SAN `502` crashes (40 examples × 15 steps) | Shadow resource oracle + fault-injecting compute/storage backends | Hypothesis-generated action sequences | Pass: `0 <= used <= limit` and exact resource conservation invariant holds after every step; crashed ops roll back cleanly. | PASS |
| PF-02 | Property-Stateless | `validate_vm_hostname()` | Normalization idempotence fuzz test (60 examples) | None | Random `[A-Za-z0-9]{1,20}` prefix/suffix + spaces | Pass: `validate(validate(x)) == validate(x)` and all chars lowercase. | PASS |
| PF-03 | Property-Stateless | `validate_cidr_block()` | Exhaustive valid IPv4 CIDR fuzzing (80 examples) | None | Random octets `[0..255]^4` and prefix `[0..32]` | Pass: Returns `True` for every generated valid CIDR. | PASS |
| PF-04 | Property-Stateless | `validate_cidr_block()` | Out-of-range octet rejection fuzzing (80 examples) | None | Random first octet `[256..999]` | Error handled: Always raises `ValueError` matching `"Invalid octet"`. | PASS |
| PF-05 | Property-Stateless | `normalize_project_code()` | Format normalization & idempotence fuzzing (60 examples) | None | Random 2–5 alpha + 3–8 digits + spaces | Pass: Uppercased `"LETTERS-DIGITS"` and idempotent under re-application. | PASS |
| PF-06 | Property-Stateless | `calculate_resource_quota_usage()` | Arithmetic monotonicity & ceiling invariant fuzzing (60 examples) | None | Random non-negative `(current, requested)` tuples | Pass: Exact sums returned; `within_limits` equals `(v<=128 and r<=512 and s<=10240)`. | PASS |

---

## 5. Novel QA Engines Verification Tests (`tests/test_novel_engines.py` — 5 Tests)

| Test ID | Categorization | Target Unit / Endpoint | Test Description | Preconditions & Mocks | Input Data | Expected & Possible Test Outcomes (Pass + Error Scenarios) | Status |
|---------|---------------|----------------------|-----------------|----------------------|-----------|-------------------------------------------------------------|---------------|
| NE-01 | Engine-Verification | `tools.mutation_tester._collect_mutants_for_file()` | Verify AST mutant discovery yields syntactically valid mutations | Reads `app/validators.py` | Source AST | Pass: Discovers ≥ 15 mutants; every mutated AST parses cleanly with `before != after`. | PASS |
| NE-02 | Engine-Verification | `tools.dead_code_eliminator` (`analyze_source_with_coverage` & `prune_dead_code`) | Verify AST + coverage fusion detects and safely prunes `UnusedFunction`, `ConstantFalseBranch`, and `PostReturnUnreachable` | Synthetic dead-code sample + uncovered lines | Python snippet + `{2,3,6,7,11}` | Pass: All 3 dead-code kinds flagged HIGH risk; pruned AST preserves active code and outputs unified diff. | PASS |
| NE-03 | Engine-Verification | `tools.dead_code_eliminator` (live `app/`) | Confirm production `app/` modules contain zero HIGH-risk dead code | Scans `app/*.py` & `tests/*.py` | Live AST reference graph | Pass: `high_findings == []`. | PASS |
| NE-04 | Engine-Verification | `tools.chaos_schema_gate.detect_contract_drift()` | Verify live OpenAPI contract passes and mutated schema drift is detected | Live `create_app()` `swagger.json` + mutated copy | Live & broken contracts | Pass: 0 live drifts; mutated `/compute/vms` removal & missing `hostname` flagged. | PASS |
| NE-05 | Engine-Verification | `tools.chaos_schema_gate.run_chaos_scenarios()` | Verify all 6 fault-injection rollback scenarios pass | Fault-injecting backends (`ConnectionError`, `TimeoutError`, `RuntimeError`) | `CHAOS-01`..`CHAOS-06` | Pass: 6/6 scenarios confirm HTTP `502` mapping, 0 orphaned resources, and full quota rollback. | PASS |

---

## Summary

| Category | Test File | Test Cases | Passed | Failed |
|----------|-----------|-----------:|-------:|-------:|
| Module-Level | `tests/test_modules.py` | 33 | 33 | 0 |
| Class & Method-Level | `tests/test_classes_methods.py` | 129 | 129 | 0 |
| Function-Level | `tests/test_functions.py` | 91 | 91 | 0 |
| Stateful & Stateless Property Fuzzing | `tests/test_property_fuzzing.py` | 6 | 6 | 0 |
| Novel QA Engines Verification | `tests/test_novel_engines.py` | 5 | 5 | 0 |
| **Total** | | **264** | **264** | **0** |

**Verified Code Coverage: 100% Statements (535/535) | 100% Branches (122/122) | Mutation Kill Score: 100.0% (70/70 Mutants Killed)**
