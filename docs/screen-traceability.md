# Screen-to-requirement map

| Screen | Access | Requirement | Implemented route / action |
|---|---|---|---|
| SCR-01 | All roles | FR1 | `/` login, generic error, role redirect |
| SCR-02 | Patient | FR2 | Patient registration toggle at `/` |
| SCR-03 | Patient | FR16 | `/screen/SCR-03` patient home |
| SCR-04 | Patient | FR6 | Active doctor directory |
| SCR-05 | Patient | FR7–FR8 | Name and specialty filters |
| SCR-06 | Patient | FR5–FR6 | Doctor details |
| SCR-07 | Patient | FR10 | Derived future time slots |
| SCR-08 | Patient | FR13 | Review slot and confirm |
| SCR-09 | Patient | FR13, FR17 | Confirmation result |
| SCR-10 | Patient | FR16 | Own appointment list |
| SCR-11 | All roles | FR16 | Role-scoped appointment details |
| SCR-12 | Patient / Staff / Administrator | FR14 | Optional reason and cancellation |
| SCR-13 | Patient | FR15 | Replacement slot reschedule |
| SCR-14 | Patient | FR3 | Own contact profile |
| SCR-15 | Patient / authorized Doctor | FR4 | Audited history view |
| SCR-16 | Patient | FR17–FR20, FR28 | Private inbox |
| SCR-17 | Patient | FR25 | Patient waitlist enrollment |
| SCR-18 | Patient | FR26 | Private queue state and leave action |
| SCR-19 | Patient | FR27–FR28 | Offer and expiry display |
| SCR-20 | Patient | FR28 | Accept / decline and fresh availability check |
| SCR-21 | Doctor | FR16 | Doctor daily dashboard |
| SCR-22 | Doctor / Staff | FR16 | Assigned or clinic appointment list |
| SCR-23 | Doctor / Staff | FR9 | Recurring schedule changes |
| SCR-24 | Doctor / Staff | FR11 | Doctor leave and closure form |
| SCR-25 | Administrator | FR12 | Clinic operating hours |
| SCR-26 | Administrator | FR5, FR8 | Doctor and specialty administration |
| SCR-27 | Administrator | FR21 | Patient account list |
| SCR-28 | Patient | FR20 | Reminder preferences; essential messages fixed on |
| SCR-29 | Administrator | FR22 | Persisted appointment/recovery report |
| SCR-30 | Administrator | FR29 | Waitlist expiry policy |
| SCR-30A | Administrator | FR29 | Policy saved confirmation |
| SCR-31 | Administrator | FR23 | Patient-facing clinic details |
| SCR-32 | Administrator | FR24 | Searchable audit events |

All screens are represented in the `/prototype` screen index. Role permissions are also enforced by the backend; the screen index does not grant backend access.
