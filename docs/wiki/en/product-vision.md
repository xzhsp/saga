# Product Vision

This page defines the product shape, user experience direction, and boundaries against alternative forms.

## Purpose

Explain why the project is choosing a resident desktop agent focused on content assembly plus single-channel web publishing, instead of a general desktop agent or a broad autopublishing tool.

## Current Decision

The product is defined as:

`a resident local desktop agent app where users submit an article, title, or link through a small window, menu bar entry, or hotkey, and the agent analyzes, rewrites, enriches, assembles, and lands the content as a WeChat Official Account web draft, while requiring explicit human confirmation before final publish.`

## Why Not A General Desktop Agent

A general desktop agent is too broad for an MVP:

- the scenario boundary is unclear
- automation stability is harder to evaluate
- the adaptation surface becomes too wide too early
- success criteria become fuzzy

A content-assembly plus WeChat publishing workflow is a stronger vertical slice:

- the user value is clear
- the workflow is complete
- success can be measured concretely
- the system can expand to more channels later

## Why Not A Pure Writing Tool

A pure writing tool does not solve the last mile:

- it does not reliably land content into a publishing backend
- it does not prove the assembled content can be used for actual distribution
- it does not close the loop between content and publishing

The project still needs a lightweight desktop app as the user-facing surface for task state, draft preview, failure pauses, and human-confirmed publishing.

## User Experience Baseline

Users should be able to:

- provide an article, title, or source link
- receive a publish-ready draft package
- inspect title, summary, body structure, image choices, and cover proposal
- let the system land the draft into the WeChat web editor
- confirm before final publish
- take over when execution fails

## Product Boundaries

The MVP does not aim for:

- multi-platform final publishing
- fully automatic final publish
- cross-platform client support
- one-shot intelligent layout for every content style
- unsupervised long-running autonomy

The MVP does aim for:

- a controlled loop from content input to WeChat draft landing
- reliable state flow and evidence capture across content assembly and publishing
- a stable canonical content package and channel-adapter foundation for later expansion
