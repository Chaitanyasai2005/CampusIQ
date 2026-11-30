# Database design (Step b)

## Tables
| Table | Purpose | Key columns |
|---|---|---|
| `users` | Every account (admin, teacher, student) | `id` PK, `role`, `username` (unique, required for admin), `email` (unique, optional), `full_name`, `password_hash`, `is_active`, `created_at`, `updated_at`, `last_login_at` |
| `teachers` | Teacher profile | `id` PK, `user_id` FK -> `users.id` (unique), `teacher_id` (unique login ID), `department` |
| `students` | Student profile | `id` PK, `user_id` FK -> `users.id` (unique), `roll_number` (unique login ID, e.g. 25FFMCA006) |

## Relationships
- `users` 1 --- 0..1 `teachers`  (a user with role `teacher` has exactly one teacher profile)
- `users` 1 --- 0..1 `students`  (a user with role `student` has exactly one student profile)
- Deleting a user deletes the matching profile (`ON DELETE CASCADE` and ORM cascade).

## Rules enforced
- Passwords are stored only as salted hashes (Werkzeug); plain text is never stored.
- Role must be admin, teacher or student (database CHECK + model validation).
- An admin must have a username (database CHECK).
- Roll numbers and teacher IDs are stored upper-case and are unique.
- A Teacher profile can only be attached to a `teacher` user; a Student profile only to a `student` user.
