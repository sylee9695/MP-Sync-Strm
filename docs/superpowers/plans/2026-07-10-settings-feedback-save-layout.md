# Settings Feedback And Save Layout Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move service test results beside their buttons and add an unsaved-settings save bar.

**Architecture:** `Settings.vue` owns all settings interaction state. Per-service test state replaces global test messages, and a saved snapshot drives dirty-state UI. CSS adds compact inline feedback and sticky save bar styles.

**Tech Stack:** Vue 3 `<script setup>`, Vite, existing CSS design system, lucide-vue icons.

---

### Task 1: Settings Interaction State

**Files:**
- Modify: `frontend/src/views/Settings.vue`

- [ ] Add `savedSettingsSnapshot`, `testResults`, `settingsSignature`, and `hasUnsavedChanges`.
- [ ] Update `load()` and `saveSettings()` to refresh the saved snapshot.
- [ ] Update `runTest(kind)` to write feedback into `testResults[kind]` instead of global message/error.
- [ ] Update setting mutations to clear only relevant global save/copy feedback when needed.

### Task 2: Settings Page Markup

**Files:**
- Modify: `frontend/src/views/Settings.vue`

- [ ] Remove global service test feedback from the page top.
- [ ] Render the selected service test result to the left of each test button.
- [ ] Render a sticky bottom save bar when `hasUnsavedChanges` is true.
- [ ] Keep the existing top `保存配置` button.

### Task 3: Styling And Verification

**Files:**
- Modify: `frontend/src/styles.css`

- [ ] Add inline test-result styling for success and error states.
- [ ] Add sticky save bar styling that stays readable on desktop and mobile.
- [ ] Run `npm --prefix frontend run build` and fix any build issues.
- [ ] Rebuild the Docker service with `docker compose up -d --build`.
