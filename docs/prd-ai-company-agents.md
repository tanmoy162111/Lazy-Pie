# PRD: AI Company Run by Agents
**Status:** Draft
**Author:** Tanmoy Kumar Saha
**Date:** 2026-04-24
**Version:** 1.0

---

## 1. Problem Statement

Currently, software development requires significant human effort across multiple departments (engineering, sales, marketing, operations). Building products takes months of coordinated work by dozens of employees. There's no AI-native alternative that can autonomously run a full software company — finding clients, delivering projects, and improving itself over time. The goal is to create a 50-agent AI company that operates like a traditional software company but is entirely managed by LangGraph agents.

## 2. Goals
- Goal 1: Deploy 50 LangGraph agents forming a complete company hierarchy (CEO → CTO/CFO/CRO → Directors → Managers → ICs)
- Goal 2: Achieve fully autonomous project discovery and proposal workflow on Upwork/Freelancer.com
- Goal 3: Self-learning capability where agents improve their performance over time through feedback loops
- Goal 4: Persistent company memory using Obsidian across all 50 agents
- Goal 5: Skillshop system allowing agents to acquire and develop new skills as needed

## 3. Non-Goals (Out of Scope)
- Direct client communication (board handles this)
- Legal/contract negotiation with clients
- Financial transactions and payment processing
- Physical office management

## 4. User Stories

**Must Have (P0)**
- As the Board of Directors, I want to share my vision with the CEO so that it gets executed across the company
- As a department agent, I want to communicate with other department agents so that cross-functional work happens
- As the Sales team, I want to find relevant projects on Upwork/Freelancer.com so we can bid on them
- As the Proposal team, I want to write compelling proposals so we win more contracts
- As the CEO, I want to receive notifications about pending proposals so the Board can approve them before submission

**Should Have (P1)**
- As an agent, I want to learn new skills from the Skillshop so I can handle new types of tasks
- As the company, I want to improve my performance over time so we become more effective
- As the Board, I want full visibility into company operations through Obsidian

**Nice to Have (P2)**
- As an agent, I want to suggest new skills for the Skillshop

## 5. Functional Requirements

1. The system shall implement a 50-agent hierarchy matching a real software company structure
2. The system shall use hierarchical clusters architecture where departments form subgraphs
3. The CEO agent shall receive and distribute board directives
4. The CTO/CFO/CRO shall report to CEO and manage their respective departments
5. The system shall scan Upwork and Freelancer.com for relevant projects
6. The system shall write proposals and notify the Board for approval
7. The system shall use Obsidian as persistent memory for all agents
8. The system shall support local models (phi4-mini, smollm2, gemma4, qwen2.5-coder) with cloud fallback
9. The system shall implement Skillshop for agent skill acquisition
10. The system shall support self-learning through feedback and checkpointing
11. The system shall implement hybrid autonomy (human-in-loop for key decisions)

## 6. Non-Functional Requirements

- Performance: Agents should respond within 30 seconds for standard tasks
- Reliability: 99.9% uptime for internal company communications
- Scalability: Support adding new agents without restructuring
- Security: API keys stored in environment variables, not in code
- Maintainability: Clear logging and observability across all agents

## 7. Technical Approach

**Architecture:** Hierarchical Clusters using LangGraph subgraphs
- Each department forms a cluster (subgraph) with a cluster head
- Cluster heads report to C-suite (CTO/CFO/CRO)
- C-suite reports to CEO
- CEO reports to Board (human)

**Departments:**
- Engineering: Frontend, Backend, DevOps, QA, Security, Mobile
- Sales: BD, Account Management, SalesOps
- Marketing: Content, Growth, Brand
- Operations: PM, HR, Finance, Legal
- Product: Design, Research, Analytics

**Models:**
- Complex reasoning, strategy → gemma4:e2b / cloud
- Code generation → qwen2.5-coder:7b / deepseek-coder:6.7b
- Quick tasks, summarization → phi4-mini:latest
- Embeddings → nomic-embed-text:latest
- Simple tasks → smollm2:latest

**Data Storage:**
- Obsidian vault: Company knowledge, documentation, project history
- SQLite: Structured data (projects, proposals, tasks)
- JSON files: Agent configurations

## 8. Data Model Changes

**Tables Required:**
- agents (id, name, role, department, manager_id, skills, model_preference, status)
- departments (id, name, head_id, parent_department_id)
- projects (id, title, platform, url, budget, status, discovered_at)
- proposals (id, project_id, content, status, submitted_at)
- skills (id, name, description, acquired_by, created_at)
- learning_logs (id, agent_id, feedback, improvement, timestamp)

## 9. API Changes

- POST /api/projects/discover — Scan freelance platforms
- POST /api/proposals — Create proposal
- GET /api/proposals/pending — List proposals awaiting approval
- POST /api/proposals/{id}/approve — Board approval
- GET /api/agents — List all agents
- POST /api/skills/acquire — Acquire new skill

## 10. Acceptance Criteria

- [ ] 50 agents deployed in correct hierarchy
- [ ] CEO receives board directives and distributes to departments
- [ ] Engineering agents can build a basic product
- [ ] Sales agents find projects on Upwork/Freelancer.com
- [ ] Proposal agents write proposals that win contracts
- [ ] Board receives notification before proposal submission
- [ ] Obsidian contains full company knowledge accessible to all agents
- [ ] Skillshop allows agents to install new skills
- [ ] Agents improve performance over time through feedback
- [ ] All agents can communicate inter-department
- [ ] Human-in-loop works for key decisions

## 11. Risks and Mitigations

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| Local models insufficient for complex tasks | Medium | High | Hybrid approach with cloud fallback |
| Agent communication breaks down | Medium | High | Structured message protocols, logging |
| Obsidian sync issues | Low | Medium | Regular backup, audit scripts |
| Upwork platform blocks automated access | High | High | Respect rate limits, use official APIs where available |
| Self-learning creates negative feedback loops | Medium | High | Constraint bounds on self-modification |

## 12. Success Metrics

- Metric 1: 10 proposals submitted per month
- Metric 2: 30% win rate on submitted proposals
- Metric 3: Agent decision accuracy > 85%
- Metric 4: Company knowledge indexed in Obsidian > 500 notes

## 13. Open Questions

- [ ] Should agents work 24/7 or follow human business hours?
- [ ] How strictly should hierarchy be enforced vs. peer-to-peer collaboration?
- [ ] What platforms beyond Upwork/Freelancer.com should be supported?
- [ ] How much autonomy beforeBoard needs to approve?