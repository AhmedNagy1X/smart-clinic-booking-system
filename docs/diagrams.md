# Implementation diagrams

## DFD context

```mermaid
flowchart LR
  P[Patient] -->|register, book, manage, waitlist| S((Smart Clinic Booking System))
  D[Doctor] -->|schedule, appointments, authorized history| S
  C[Clinic staff / administrator] -->|clinic operations, reports, audit| S
  S -->|confirmation, reminder, change notice| N[Notification Gateway]
```

## DFD level 1

```mermaid
flowchart LR
  P[Patient] --> ID[Identity S1]
  P --> CAT[Doctor Catalog S3]
  P --> AV[Slot Availability S5]
  P --> APPT[Appointment S6]
  P --> WL[Waitlist S12]
  D[Doctor] --> SCH[Schedule S4]
  D --> REC[Patient Record S2]
  C[Clinic staff / admin] --> ADMIN[User Administration S9]
  C --> CLINIC[Clinic Info & Reporting S10]
  APPT --> AV
  APPT --> NOTIFY[Notification Delivery S8]
  WL --> APPT
  WL --> NOTIFY
  REC --> AUDIT[Audit S11]
  ADMIN --> AUDIT
  CLINIC --> AUDIT
  ID --> DB[(PostgreSQL)]
  CAT --> DB
  SCH --> DB
  AV --> DB
  APPT --> DB
  WL --> DB
  NOTIFY --> DB
  AUDIT --> DB
  NOTIFY --> NG[External Notification Gateway]
```

## Booking sequence

```mermaid
sequenceDiagram
  actor Patient
  participant UI as React app
  participant API as Appointment service
  participant Slots as Availability service
  participant DB as PostgreSQL
  participant Notify as Notification service
  Patient->>UI: Choose doctor and time
  UI->>Slots: Request current availability
  Slots->>DB: Read hours, schedule, exceptions and bookings
  Slots-->>UI: Available times
  Patient->>UI: Confirm booking
  UI->>API: POST appointment
  API->>Slots: Recheck selected time
  API->>DB: Insert confirmed appointment (unique doctor/time)
  DB-->>API: Commit or conflict
  API->>Notify: Persist confirmation and reminder
  API-->>UI: Confirmed result
```

## Slot recovery sequence

```mermaid
sequenceDiagram
  actor Staff
  participant Appt as Appointment service
  participant WL as Waitlist service
  participant DB as PostgreSQL
  actor Patient
  Staff->>Appt: Cancel appointment
  Appt->>DB: Mark cancelled
  Appt->>WL: Offer recovered time
  WL->>DB: Select earliest matching active entry
  WL->>DB: Save one expiring offer and inbox notice
  Patient->>WL: Accept or decline
  alt accept and still available
    WL->>DB: Recheck and create appointment
  else decline, expiry, or conflict
    WL->>DB: Record outcome, choose next eligible entry
  end
```
