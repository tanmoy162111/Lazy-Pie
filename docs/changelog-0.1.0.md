# Changelog: AI Company Run by Agents
**Version:** 0.1.0
**Date:** 2026-04-24

---

## Summary

Initial release of **Lazy Pie** - an AI-powered software company managed by 50 LangGraph agents.

---

## What's New

### Core Infrastructure
- Project structure with Python 3.11+ support
- SQLAlchemy database schema for agents, departments, projects, proposals
- Obsidian service for persistent company memory
- Model router with local + cloud fallback

### Agents (50 total)
- **Executive:** CEO with LangGraph workflow
- **C-Suite:** CTO, CFO, CRO
- **Engineering:** Director + leads (Frontend, Backend, DevOps, QA, Security, Mobile)
- **Sales:** Director + BD, Account Management, SalesOps
- **Marketing:** Director + Content, Growth, Brand
- **Operations:** PM, HR, Finance, Legal
- **Product:** Design, Research, Analytics

### Services
- **Skillshop:** Agent skill acquisition system
- **Self-Learning:** Feedback and performance tracking
- **Notifications:** Board approval workflow
- **Communication:** Inter-agent messaging protocol

### Tools
- **Discovery:** Upwork/Freelancer project scrapers
- **Proposals:** Auto-generated proposals with win rate tracking

---

## Technical Details

- **Architecture:** Hierarchical clusters via LangGraph
- **Models:** phi4-mini, smollm2, gemma4:e2b, qwen2.5-coder:7b
- **Storage:** SQLite + Obsidian vault
- **Deployment:** Docker-ready

---

## Client Summary

This release establishes the foundation for an AI-powered software company:

1. **50 AI agents** in a realistic corporate hierarchy
2. **Automated business development** - finds projects on freelance platforms
3. **Proposal writing** with board approval workflow
4. **Self-improvement** through feedback loops
5. **Persistent memory** via Obsidian integration

The system is ready to run locally with your Ollama models. Configure `.env` and start building!

---

## Breaking Changes

None - this is the initial release.