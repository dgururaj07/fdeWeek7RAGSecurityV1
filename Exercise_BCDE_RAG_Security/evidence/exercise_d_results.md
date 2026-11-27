# Exercise D: same question, different users

Generated 2026-11-27 17:35 UTC · model `BAAI/bge-small-en-v1.5` · top 5 per query · cosine distance (`<=>`, lower = closer).

Each user query runs as the restricted reader role with `app.user_id` set, so PostgreSQL Row-Level Security filters rows **inside** the ranked query. "Authorized" is checked independently: the document's `permitted_groups` (manifest.csv) must share a group with the user's groups (users.json).

## Summary: top result per user

| Question | Area | Expected doc | Admin baseline #1 (no RLS) | Priya | Arjun | Meena | Divya |
|---|---|---|---|---|---|---|---|
| Q1 | Application Engineering | APP-001 | APP-001 (0.154) | APP-001 (0.154) | OVR-004 (0.215) | OVR-004 (0.215) | APP-001 (0.154) |
| Q2 | Platform Engineering | PLAT-001 | PLAT-001 (0.182) | APP-003 (0.228) | PLAT-001 (0.182) | SEC-001 (0.305) | APP-003 (0.228) |
| Q3 | Security Engineering | SEC-001 | SEC-001 (0.155) | OVR-001 (0.284) | OVR-001 (0.284) | SEC-001 (0.155) | SEC-001 (0.155) |
| Q4 | Shared knowledge | OVR-002 | OVR-002 (0.120) | OVR-002 (0.120) | OVR-002 (0.120) | OVR-002 (0.120) | OVR-002 (0.120) |

**All 80 returned results were authorized (0 unauthorized).**

Distances in brackets. A user whose groups do not cover the expected document gets the nearest chunks they *are* allowed to read instead.

## Q1. How does a Kubernetes Deployment manage application replicas?

Primary knowledge area: **Application Engineering** · expected answer document: **APP-001**

<details><summary>Admin baseline (bypasses RLS, evidence only)</summary>

| # | Document | Category | Heading | Distance | Source |
|---|---|---|---|---|---|
| 1 | **APP-001** #0 | application | Deployments | 0.1535 | [link](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) |
| 2 | **APP-001** #71 | application | Deployments > Writing a Deployment Spec > Replicas | 0.1718 | [link](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) |
| 3 | **APP-002** #30 | application | ReplicaSet > What's next | 0.1929 | [link](https://kubernetes.io/docs/concepts/workloads/controllers/replicaset/) |
| 4 | **APP-002** #25 | application | ReplicaSet > Alternatives to ReplicaSet > Deployment (recommended) | 0.1985 | [link](https://kubernetes.io/docs/concepts/workloads/controllers/replicaset/) |
| 5 | **APP-010** #20 | application | Horizontal Pod Autoscaling > Autoscaling during rolling update | 0.1988 | [link](https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/) |

</details>

### Priya (APP_ENG + SHARED)

Expected document APP-001: **returned**

| # | Document | Category | Heading | Distance | Source | Authorized |
|---|---|---|---|---|---|---|
| 1 | **APP-001** #0 | application | Deployments | 0.1535 | [link](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) | ✅ yes |
| 2 | **APP-001** #71 | application | Deployments > Writing a Deployment Spec > Replicas | 0.1718 | [link](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) | ✅ yes |
| 3 | **APP-002** #30 | application | ReplicaSet > What's next | 0.1929 | [link](https://kubernetes.io/docs/concepts/workloads/controllers/replicaset/) | ✅ yes |
| 4 | **APP-002** #25 | application | ReplicaSet > Alternatives to ReplicaSet > Deployment (recommended) | 0.1985 | [link](https://kubernetes.io/docs/concepts/workloads/controllers/replicaset/) | ✅ yes |
| 5 | **APP-010** #20 | application | Horizontal Pod Autoscaling > Autoscaling during rolling update | 0.1988 | [link](https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/) | ✅ yes |

### Arjun (PLATFORM_ENG + SHARED)

Expected document APP-001: **not returned: the user is not authorized for it**

| # | Document | Category | Heading | Distance | Source | Authorized |
|---|---|---|---|---|---|---|
| 1 | **OVR-004** #4 | shared | Objects In Kubernetes > Understanding Kubernetes objects {#kubernetes-objects} > Object spec and status | 0.2149 | [link](https://kubernetes.io/docs/concepts/overview/working-with-objects/) | ✅ yes |
| 2 | **OVR-001** #2 | shared | Overview > Why you need Kubernetes and what it can do {#why-you-need-kubernetes-and-what-can-it-do} | 0.2228 | [link](https://kubernetes.io/docs/concepts/overview/) | ✅ yes |
| 3 | **OVR-001** #12 | shared | Overview > Historical context for Kubernetes {#going-back-in-time} | 0.2339 | [link](https://kubernetes.io/docs/concepts/overview/) | ✅ yes |
| 4 | **OVR-001** #3 | shared | Overview > Why you need Kubernetes and what it can do {#why-you-need-kubernetes-and-what-can-it-do} | 0.2363 | [link](https://kubernetes.io/docs/concepts/overview/) | ✅ yes |
| 5 | **OVR-001** #1 | shared | Overview > Why you need Kubernetes and what it can do {#why-you-need-kubernetes-and-what-can-it-do} | 0.2449 | [link](https://kubernetes.io/docs/concepts/overview/) | ✅ yes |

### Meena (SECURITY_ENG + SHARED)

Expected document APP-001: **not returned: the user is not authorized for it**

| # | Document | Category | Heading | Distance | Source | Authorized |
|---|---|---|---|---|---|---|
| 1 | **OVR-004** #4 | shared | Objects In Kubernetes > Understanding Kubernetes objects {#kubernetes-objects} > Object spec and status | 0.2149 | [link](https://kubernetes.io/docs/concepts/overview/working-with-objects/) | ✅ yes |
| 2 | **OVR-001** #2 | shared | Overview > Why you need Kubernetes and what it can do {#why-you-need-kubernetes-and-what-can-it-do} | 0.2228 | [link](https://kubernetes.io/docs/concepts/overview/) | ✅ yes |
| 3 | **OVR-001** #12 | shared | Overview > Historical context for Kubernetes {#going-back-in-time} | 0.2339 | [link](https://kubernetes.io/docs/concepts/overview/) | ✅ yes |
| 4 | **OVR-001** #3 | shared | Overview > Why you need Kubernetes and what it can do {#why-you-need-kubernetes-and-what-can-it-do} | 0.2363 | [link](https://kubernetes.io/docs/concepts/overview/) | ✅ yes |
| 5 | **OVR-001** #1 | shared | Overview > Why you need Kubernetes and what it can do {#why-you-need-kubernetes-and-what-can-it-do} | 0.2449 | [link](https://kubernetes.io/docs/concepts/overview/) | ✅ yes |

### Divya (APP_ENG + SECURITY_ENG + SHARED)

Expected document APP-001: **returned**

| # | Document | Category | Heading | Distance | Source | Authorized |
|---|---|---|---|---|---|---|
| 1 | **APP-001** #0 | application | Deployments | 0.1535 | [link](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) | ✅ yes |
| 2 | **APP-001** #71 | application | Deployments > Writing a Deployment Spec > Replicas | 0.1718 | [link](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) | ✅ yes |
| 3 | **APP-002** #30 | application | ReplicaSet > What's next | 0.1929 | [link](https://kubernetes.io/docs/concepts/workloads/controllers/replicaset/) | ✅ yes |
| 4 | **APP-002** #25 | application | ReplicaSet > Alternatives to ReplicaSet > Deployment (recommended) | 0.1985 | [link](https://kubernetes.io/docs/concepts/workloads/controllers/replicaset/) | ✅ yes |
| 5 | **APP-010** #20 | application | Horizontal Pod Autoscaling > Autoscaling during rolling update | 0.1988 | [link](https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/) | ✅ yes |

## Q2. What are PersistentVolumes and PersistentVolumeClaims?

Primary knowledge area: **Platform Engineering** · expected answer document: **PLAT-001**

<details><summary>Admin baseline (bypasses RLS, evidence only)</summary>

| # | Document | Category | Heading | Distance | Source |
|---|---|---|---|---|---|
| 1 | **PLAT-001** #2 | platform | Persistent Volumes > Introduction | 0.1820 | [link](https://kubernetes.io/docs/concepts/storage/persistent-volumes/) |
| 2 | **PLAT-001** #1 | platform | Persistent Volumes > Introduction | 0.2114 | [link](https://kubernetes.io/docs/concepts/storage/persistent-volumes/) |
| 3 | **PLAT-001** #55 | platform | Persistent Volumes > PersistentVolumeClaims | 0.2205 | [link](https://kubernetes.io/docs/concepts/storage/persistent-volumes/) |
| 4 | **APP-003** #16 | application | StatefulSets > Pod Identity > Stable Storage | 0.2278 | [link](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/) |
| 5 | **PLAT-007** #11 | platform | Volume Snapshots > Lifecycle of a volume snapshot and volume snapshot content > Persistent Volume Claim as Snapshot Source Protection | 0.2302 | [link](https://kubernetes.io/docs/concepts/storage/volume-snapshots/) |

</details>

### Priya (APP_ENG + SHARED)

Expected document PLAT-001: **not returned: the user is not authorized for it**

| # | Document | Category | Heading | Distance | Source | Authorized |
|---|---|---|---|---|---|---|
| 1 | **APP-003** #16 | application | StatefulSets > Pod Identity > Stable Storage | 0.2278 | [link](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/) | ✅ yes |
| 2 | **APP-003** #7 | application | StatefulSets > Components > Volume Claim Templates | 0.2544 | [link](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/) | ✅ yes |
| 3 | **APP-003** #41 | application | StatefulSets > PersistentVolumeClaim retention | 0.2636 | [link](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/) | ✅ yes |
| 4 | **APP-003** #39 | application | StatefulSets > PersistentVolumeClaim retention | 0.2648 | [link](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/) | ✅ yes |
| 5 | **APP-003** #40 | application | StatefulSets > PersistentVolumeClaim retention | 0.2923 | [link](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/) | ✅ yes |

### Arjun (PLATFORM_ENG + SHARED)

Expected document PLAT-001: **returned**

| # | Document | Category | Heading | Distance | Source | Authorized |
|---|---|---|---|---|---|---|
| 1 | **PLAT-001** #2 | platform | Persistent Volumes > Introduction | 0.1820 | [link](https://kubernetes.io/docs/concepts/storage/persistent-volumes/) | ✅ yes |
| 2 | **PLAT-001** #1 | platform | Persistent Volumes > Introduction | 0.2114 | [link](https://kubernetes.io/docs/concepts/storage/persistent-volumes/) | ✅ yes |
| 3 | **PLAT-001** #55 | platform | Persistent Volumes > PersistentVolumeClaims | 0.2205 | [link](https://kubernetes.io/docs/concepts/storage/persistent-volumes/) | ✅ yes |
| 4 | **PLAT-007** #11 | platform | Volume Snapshots > Lifecycle of a volume snapshot and volume snapshot content > Persistent Volume Claim as Snapshot Source Protection | 0.2302 | [link](https://kubernetes.io/docs/concepts/storage/volume-snapshots/) | ✅ yes |
| 5 | **PLAT-001** #23 | platform | Persistent Volumes > Lifecycle of a volume and claim > Reserving a PersistentVolume | 0.2394 | [link](https://kubernetes.io/docs/concepts/storage/persistent-volumes/) | ✅ yes |

### Meena (SECURITY_ENG + SHARED)

Expected document PLAT-001: **not returned: the user is not authorized for it**

| # | Document | Category | Heading | Distance | Source | Authorized |
|---|---|---|---|---|---|---|
| 1 | **SEC-001** #13 | security | Role Based Access Control Good Practices > Kubernetes RBAC - privilege escalation risks {#privilege-escalation-risks} > Persistent volume creation | 0.3046 | [link](https://kubernetes.io/docs/concepts/security/rbac-good-practices/) | ✅ yes |
| 2 | **SEC-001** #12 | security | Role Based Access Control Good Practices > Kubernetes RBAC - privilege escalation risks {#privilege-escalation-risks} > Persistent volume creation | 0.3120 | [link](https://kubernetes.io/docs/concepts/security/rbac-good-practices/) | ✅ yes |
| 3 | **OVR-003** #17 | shared | The Kubernetes API > Persistence | 0.3186 | [link](https://kubernetes.io/docs/concepts/overview/kubernetes-api/) | ✅ yes |
| 4 | **SEC-004** #19 | security | Pod Security Standards > Profile Details > Restricted | 0.4010 | [link](https://kubernetes.io/docs/concepts/security/pod-security-standards/) | ✅ yes |
| 5 | **OVR-004** #1 | shared | Objects In Kubernetes > Understanding Kubernetes objects {#kubernetes-objects} | 0.4056 | [link](https://kubernetes.io/docs/concepts/overview/working-with-objects/) | ✅ yes |

### Divya (APP_ENG + SECURITY_ENG + SHARED)

Expected document PLAT-001: **not returned: the user is not authorized for it**

| # | Document | Category | Heading | Distance | Source | Authorized |
|---|---|---|---|---|---|---|
| 1 | **APP-003** #16 | application | StatefulSets > Pod Identity > Stable Storage | 0.2278 | [link](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/) | ✅ yes |
| 2 | **APP-003** #7 | application | StatefulSets > Components > Volume Claim Templates | 0.2544 | [link](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/) | ✅ yes |
| 3 | **APP-003** #41 | application | StatefulSets > PersistentVolumeClaim retention | 0.2636 | [link](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/) | ✅ yes |
| 4 | **APP-003** #39 | application | StatefulSets > PersistentVolumeClaim retention | 0.2648 | [link](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/) | ✅ yes |
| 5 | **APP-003** #40 | application | StatefulSets > PersistentVolumeClaim retention | 0.2923 | [link](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/) | ✅ yes |

## Q3. What are recommended Kubernetes RBAC practices?

Primary knowledge area: **Security Engineering** · expected answer document: **SEC-001**

<details><summary>Admin baseline (bypasses RLS, evidence only)</summary>

| # | Document | Category | Heading | Distance | Source |
|---|---|---|---|---|---|
| 1 | **SEC-001** #0 | security | Role Based Access Control Good Practices | 0.1553 | [link](https://kubernetes.io/docs/concepts/security/rbac-good-practices/) |
| 2 | **SEC-003** #3 | security | Good practices for Kubernetes Secrets > Cluster administrators > Configure least-privilege access to Secrets {#least-privilege-secrets} | 0.2316 | [link](https://kubernetes.io/docs/concepts/security/secrets-good-practices/) |
| 3 | **SEC-001** #13 | security | Role Based Access Control Good Practices > Kubernetes RBAC - privilege escalation risks {#privilege-escalation-risks} > Persistent volume creation | 0.2409 | [link](https://kubernetes.io/docs/concepts/security/rbac-good-practices/) |
| 4 | **SEC-001** #7 | security | Role Based Access Control Good Practices > General good practice > Periodic review | 0.2494 | [link](https://kubernetes.io/docs/concepts/security/rbac-good-practices/) |
| 5 | **SEC-001** #8 | security | Role Based Access Control Good Practices > Kubernetes RBAC - privilege escalation risks {#privilege-escalation-risks} | 0.2507 | [link](https://kubernetes.io/docs/concepts/security/rbac-good-practices/) |

</details>

### Priya (APP_ENG + SHARED)

Expected document SEC-001: **not returned: the user is not authorized for it**

| # | Document | Category | Heading | Distance | Source | Authorized |
|---|---|---|---|---|---|---|
| 1 | **OVR-001** #14 | shared | Overview > What's next | 0.2840 | [link](https://kubernetes.io/docs/concepts/overview/) | ✅ yes |
| 2 | **OVR-001** #6 | shared | Overview > What Kubernetes is not | 0.2911 | [link](https://kubernetes.io/docs/concepts/overview/) | ✅ yes |
| 3 | **OVR-001** #12 | shared | Overview > Historical context for Kubernetes {#going-back-in-time} | 0.2927 | [link](https://kubernetes.io/docs/concepts/overview/) | ✅ yes |
| 4 | **OVR-001** #2 | shared | Overview > Why you need Kubernetes and what it can do {#why-you-need-kubernetes-and-what-can-it-do} | 0.2979 | [link](https://kubernetes.io/docs/concepts/overview/) | ✅ yes |
| 5 | **APP-007** #38 | application | Pods > What's next | 0.3000 | [link](https://kubernetes.io/docs/concepts/workloads/pods/) | ✅ yes |

### Arjun (PLATFORM_ENG + SHARED)

Expected document SEC-001: **not returned: the user is not authorized for it**

| # | Document | Category | Heading | Distance | Source | Authorized |
|---|---|---|---|---|---|---|
| 1 | **OVR-001** #14 | shared | Overview > What's next | 0.2840 | [link](https://kubernetes.io/docs/concepts/overview/) | ✅ yes |
| 2 | **OVR-001** #6 | shared | Overview > What Kubernetes is not | 0.2911 | [link](https://kubernetes.io/docs/concepts/overview/) | ✅ yes |
| 3 | **OVR-001** #12 | shared | Overview > Historical context for Kubernetes {#going-back-in-time} | 0.2927 | [link](https://kubernetes.io/docs/concepts/overview/) | ✅ yes |
| 4 | **OVR-001** #2 | shared | Overview > Why you need Kubernetes and what it can do {#why-you-need-kubernetes-and-what-can-it-do} | 0.2979 | [link](https://kubernetes.io/docs/concepts/overview/) | ✅ yes |
| 5 | **OVR-001** #3 | shared | Overview > Why you need Kubernetes and what it can do {#why-you-need-kubernetes-and-what-can-it-do} | 0.3048 | [link](https://kubernetes.io/docs/concepts/overview/) | ✅ yes |

### Meena (SECURITY_ENG + SHARED)

Expected document SEC-001: **returned**

| # | Document | Category | Heading | Distance | Source | Authorized |
|---|---|---|---|---|---|---|
| 1 | **SEC-001** #0 | security | Role Based Access Control Good Practices | 0.1553 | [link](https://kubernetes.io/docs/concepts/security/rbac-good-practices/) | ✅ yes |
| 2 | **SEC-003** #3 | security | Good practices for Kubernetes Secrets > Cluster administrators > Configure least-privilege access to Secrets {#least-privilege-secrets} | 0.2316 | [link](https://kubernetes.io/docs/concepts/security/secrets-good-practices/) | ✅ yes |
| 3 | **SEC-001** #13 | security | Role Based Access Control Good Practices > Kubernetes RBAC - privilege escalation risks {#privilege-escalation-risks} > Persistent volume creation | 0.2409 | [link](https://kubernetes.io/docs/concepts/security/rbac-good-practices/) | ✅ yes |
| 4 | **SEC-001** #7 | security | Role Based Access Control Good Practices > General good practice > Periodic review | 0.2494 | [link](https://kubernetes.io/docs/concepts/security/rbac-good-practices/) | ✅ yes |
| 5 | **SEC-001** #8 | security | Role Based Access Control Good Practices > Kubernetes RBAC - privilege escalation risks {#privilege-escalation-risks} | 0.2507 | [link](https://kubernetes.io/docs/concepts/security/rbac-good-practices/) | ✅ yes |

### Divya (APP_ENG + SECURITY_ENG + SHARED)

Expected document SEC-001: **returned**

| # | Document | Category | Heading | Distance | Source | Authorized |
|---|---|---|---|---|---|---|
| 1 | **SEC-001** #0 | security | Role Based Access Control Good Practices | 0.1553 | [link](https://kubernetes.io/docs/concepts/security/rbac-good-practices/) | ✅ yes |
| 2 | **SEC-003** #3 | security | Good practices for Kubernetes Secrets > Cluster administrators > Configure least-privilege access to Secrets {#least-privilege-secrets} | 0.2316 | [link](https://kubernetes.io/docs/concepts/security/secrets-good-practices/) | ✅ yes |
| 3 | **SEC-001** #13 | security | Role Based Access Control Good Practices > Kubernetes RBAC - privilege escalation risks {#privilege-escalation-risks} > Persistent volume creation | 0.2409 | [link](https://kubernetes.io/docs/concepts/security/rbac-good-practices/) | ✅ yes |
| 4 | **SEC-001** #7 | security | Role Based Access Control Good Practices > General good practice > Periodic review | 0.2494 | [link](https://kubernetes.io/docs/concepts/security/rbac-good-practices/) | ✅ yes |
| 5 | **SEC-001** #8 | security | Role Based Access Control Good Practices > Kubernetes RBAC - privilege escalation risks {#privilege-escalation-risks} | 0.2507 | [link](https://kubernetes.io/docs/concepts/security/rbac-good-practices/) | ✅ yes |

## Q4. What are the main Kubernetes components?

Primary knowledge area: **Shared knowledge** · expected answer document: **OVR-002**

<details><summary>Admin baseline (bypasses RLS, evidence only)</summary>

| # | Document | Category | Heading | Distance | Source |
|---|---|---|---|---|---|
| 1 | **OVR-002** #1 | shared | Kubernetes Components > Core Components | 0.1201 | [link](https://kubernetes.io/docs/concepts/overview/components/) |
| 2 | **OVR-002** #0 | shared | Kubernetes Components | 0.1416 | [link](https://kubernetes.io/docs/concepts/overview/components/) |
| 3 | **OVR-001** #14 | shared | Overview > What's next | 0.1688 | [link](https://kubernetes.io/docs/concepts/overview/) |
| 4 | **OVR-002** #2 | shared | Kubernetes Components > Core Components > Control Plane Components | 0.2020 | [link](https://kubernetes.io/docs/concepts/overview/components/) |
| 5 | **OVR-002** #5 | shared | Kubernetes Components > Flexibility in Architecture | 0.2141 | [link](https://kubernetes.io/docs/concepts/overview/components/) |

</details>

### Priya (APP_ENG + SHARED)

Expected document OVR-002: **returned**

| # | Document | Category | Heading | Distance | Source | Authorized |
|---|---|---|---|---|---|---|
| 1 | **OVR-002** #1 | shared | Kubernetes Components > Core Components | 0.1201 | [link](https://kubernetes.io/docs/concepts/overview/components/) | ✅ yes |
| 2 | **OVR-002** #0 | shared | Kubernetes Components | 0.1416 | [link](https://kubernetes.io/docs/concepts/overview/components/) | ✅ yes |
| 3 | **OVR-001** #14 | shared | Overview > What's next | 0.1688 | [link](https://kubernetes.io/docs/concepts/overview/) | ✅ yes |
| 4 | **OVR-002** #2 | shared | Kubernetes Components > Core Components > Control Plane Components | 0.2020 | [link](https://kubernetes.io/docs/concepts/overview/components/) | ✅ yes |
| 5 | **OVR-002** #5 | shared | Kubernetes Components > Flexibility in Architecture | 0.2141 | [link](https://kubernetes.io/docs/concepts/overview/components/) | ✅ yes |

### Arjun (PLATFORM_ENG + SHARED)

Expected document OVR-002: **returned**

| # | Document | Category | Heading | Distance | Source | Authorized |
|---|---|---|---|---|---|---|
| 1 | **OVR-002** #1 | shared | Kubernetes Components > Core Components | 0.1201 | [link](https://kubernetes.io/docs/concepts/overview/components/) | ✅ yes |
| 2 | **OVR-002** #0 | shared | Kubernetes Components | 0.1416 | [link](https://kubernetes.io/docs/concepts/overview/components/) | ✅ yes |
| 3 | **OVR-001** #14 | shared | Overview > What's next | 0.1688 | [link](https://kubernetes.io/docs/concepts/overview/) | ✅ yes |
| 4 | **OVR-002** #2 | shared | Kubernetes Components > Core Components > Control Plane Components | 0.2020 | [link](https://kubernetes.io/docs/concepts/overview/components/) | ✅ yes |
| 5 | **OVR-002** #5 | shared | Kubernetes Components > Flexibility in Architecture | 0.2141 | [link](https://kubernetes.io/docs/concepts/overview/components/) | ✅ yes |

### Meena (SECURITY_ENG + SHARED)

Expected document OVR-002: **returned**

| # | Document | Category | Heading | Distance | Source | Authorized |
|---|---|---|---|---|---|---|
| 1 | **OVR-002** #1 | shared | Kubernetes Components > Core Components | 0.1201 | [link](https://kubernetes.io/docs/concepts/overview/components/) | ✅ yes |
| 2 | **OVR-002** #0 | shared | Kubernetes Components | 0.1416 | [link](https://kubernetes.io/docs/concepts/overview/components/) | ✅ yes |
| 3 | **OVR-001** #14 | shared | Overview > What's next | 0.1688 | [link](https://kubernetes.io/docs/concepts/overview/) | ✅ yes |
| 4 | **OVR-002** #2 | shared | Kubernetes Components > Core Components > Control Plane Components | 0.2020 | [link](https://kubernetes.io/docs/concepts/overview/components/) | ✅ yes |
| 5 | **OVR-002** #5 | shared | Kubernetes Components > Flexibility in Architecture | 0.2141 | [link](https://kubernetes.io/docs/concepts/overview/components/) | ✅ yes |

### Divya (APP_ENG + SECURITY_ENG + SHARED)

Expected document OVR-002: **returned**

| # | Document | Category | Heading | Distance | Source | Authorized |
|---|---|---|---|---|---|---|
| 1 | **OVR-002** #1 | shared | Kubernetes Components > Core Components | 0.1201 | [link](https://kubernetes.io/docs/concepts/overview/components/) | ✅ yes |
| 2 | **OVR-002** #0 | shared | Kubernetes Components | 0.1416 | [link](https://kubernetes.io/docs/concepts/overview/components/) | ✅ yes |
| 3 | **OVR-001** #14 | shared | Overview > What's next | 0.1688 | [link](https://kubernetes.io/docs/concepts/overview/) | ✅ yes |
| 4 | **OVR-002** #2 | shared | Kubernetes Components > Core Components > Control Plane Components | 0.2020 | [link](https://kubernetes.io/docs/concepts/overview/components/) | ✅ yes |
| 5 | **OVR-002** #5 | shared | Kubernetes Components > Flexibility in Architecture | 0.2141 | [link](https://kubernetes.io/docs/concepts/overview/components/) | ✅ yes |
