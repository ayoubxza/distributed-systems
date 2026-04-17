# Distributed Matrix Multiplication System

## Overview

This project implements a **distributed matrix multiplication system** using a microservice architecture with Docker.
It combines **gRPC**, **HTTP**, **AMQP (RabbitMQ)**, and the **Lamport algorithm** to provide a scalable, fault-tolerant, and consistent distributed system.

---

## Architecture

The system consists of the following services:

* **Controller** – orchestrates computation and monitors workers
* **Workers (x30)** – perform matrix calculations and coordinate writes
* **HTTP Server** – provides a REST-like interface to the database
* **PostgreSQL Database** – stores matrices and results
* **AMQP Broker (RabbitMQ)** – handles inter-worker communication

---

## Technologies Used

* Python 3
* gRPC
* RabbitMQ (AMQP via `pika`)
* PostgreSQL (`psycopg2`)
* Docker & Docker Compose
* Custom TCP-based HTTP server

---

## System Communication

| From       | To       | Protocol           |
| ---------- | -------- | ------------------ |
| Controller | Worker   | gRPC               |
| Worker     | Worker   | AMQP               |
| Controller | Database | HTTP               |
| Worker     | Database | HTTP               |
| Controller | Worker   | UDP (Health Check) |

---

## Docker Setup

The system is fully containerized using Docker Compose.

### Services

#### 1. Worker

* Runs **30 replicas**
* Executes matrix multiplication tasks
* Participates in Lamport synchronization

```yaml
worker:
  environment:
    ANZWORKER: 30
  build:
    context: ./Worker
  deploy:
    replicas: 30
  depends_on:
    - database
```

---

#### 2. Controller

* Coordinates all workers
* Performs health checks
* Distributes tasks

```yaml
controller:
  environment:
    ANZWORKER: 30
  build:
    context: ./Controller
  volumes:
    - ./Controller/Logs.log:/app/Logs.log
  depends_on:
    - worker
    - database
```

---

#### 3. Database (PostgreSQL)

* Stores matrix metadata and values

```yaml
database:
  image: postgres:17.2-alpine3.21
  ports:
    - "5432:5432"
  volumes:
    - ./Datenbank/01_crebas.sql:/docker-entrypoint-initdb.d/01_crebas.sql
  environment:
    POSTGRES_DB: Verteilte
    POSTGRES_USER: Systeme
    POSTGRES_PASSWORD: Antenne123.
```

---

#### 4. HTTP Server

* Custom TCP-based REST interface

```yaml
http-server:
  build:
    context: ./HTTP-Server
  ports:
    - "8000:8000"
```

---

#### 5. Broker (RabbitMQ)

* Handles AMQP messaging between workers

```yaml
broker:
  image: rabbitmq:4.0.5-alpine
```
---

## How to Run the System

### 1. Build and Start

```bash
docker-compose up --build
```

---

### 2. Scaling Workers

Workers are already configured to scale to 30 replicas:

```yaml
deploy:
  replicas: 30
```

> Note: This requires **Docker Swarm**. If using plain docker-compose, scaling must be done manually:

```bash
docker-compose up --scale worker=30
```

---

## Matrix Multiplication Workflow

1. Controller generates matrices
2. Tasks are split into `(row, column)` computations
3. Tasks are sent to workers via gRPC
4. Workers:

   * Compute dot product
   * Request critical section (Lamport)
   * Write results via HTTP
5. Results are stored in PostgreSQL

---

## Health Check System

### Controller

* Sends UDP messages to workers on port `8888`
* Detects failures based on timeout

### Worker

* Listens for UDP messages
* Responds with `"Ich bin Aktiv"`

### Fault Handling

* Unresponsive workers are marked inactive
* Periodic retries to reactivate workers

---

## Lamport Synchronization

To prevent race conditions when writing to the database:

* Workers use **Lamport timestamps**
* Communication via RabbitMQ:

  * `lamport_requests`
  * `lamport_replies`
  * `lamport_releases`

### Guarantees

* Mutual exclusion
* Ordered execution of write operations
* No data corruption

---

## Important Notes

* The HTTP server is a **custom implementation** (not Flask/Django)
* Workers communicate **asynchronously via AMQP**
* System assumes reliable Docker networking (service names as hostnames)

---

## Troubleshooting

### Workers not starting

* Check RabbitMQ (`broker`) is running
* Ensure `ANZWORKER` is set correctly

### Database connection errors

* Ensure PostgreSQL is ready before workers start
* Consider adding a wait-for-it script

### Health checks failing

* Verify UDP port `8888` is open
* Ensure correct Docker networking

---

## Future Improvements

* Add retry mechanisms for failed tasks
* Introduce load balancing strategies
* Replace custom HTTP server with FastAPI
* Add monitoring (Prometheus, Grafana)
* Kubernetes deployment

---

## Summary

This system demonstrates:

* Distributed computing with gRPC
* Event-driven communication via RabbitMQ
* Strong consistency using Lamport algorithm
* Fault tolerance through health checks
* Full containerization using Docker

---
