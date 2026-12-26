# OpenKundi Installation Guide

This guide will explain how to install and run OpenKundi.

The project is currently in the planning and environment preparation stage. The commands below are placeholders until the application and Docker configuration have been implemented.

## Deployment Options

OpenKundi is intended to support:

1. Local development.
2. Docker-based self-hosting.
3. Hosted multi-tenant deployment.
4. Private organizational deployment.

## Prerequisites

The planned development environment includes:

- Ubuntu or another supported Linux distribution.
- Git.
- Node.js LTS.
- pnpm.
- Python managed with uv.
- Docker Engine.
- Docker Compose.
- PostgreSQL.
- Redis.

PostgreSQL and Redis will initially be provided through the Docker development environment where practical.

## Installation

The final installation instructions will cover:

1. Obtaining the source code.
2. Configuring environment variables.
3. Starting infrastructure services.
4. Installing frontend dependencies.
5. Installing backend dependencies.
6. Running database migrations.
7. Starting the frontend and backend.
8. Running automated tests.

## Configuration

Refer to ENVIRONMENT.md for configuration requirements.

## Database

OpenKundi uses PostgreSQL as its primary database.

Database migrations will be managed with Alembic.

## Security

Never expose production credentials in source code.

Use secure secrets management and private storage for production configuration.

## Production Deployment

Production instructions will include:

- HTTPS configuration.
- Database security.
- Private file storage.
- Background worker configuration.
- Backup and recovery.
- Logging and monitoring.
- Updates and migration procedures.

## Status

**Installation instructions are pending the initial implementation.**

This document will be updated with tested commands before the first public release.