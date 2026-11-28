# Nexus ERP Git and Contribution Rules

## 1. Branch Structure

Permanent branches:

- `main`: tested and release-ready code only
- `develop`: integrated feature code

Every feature, bug fix, and documentation change uses a temporary branch created from `develop`.

Examples:

```text
feature/react-dashboard
feature/company-api
feature/customer-crud
bugfix/sales-total
docs/database-schema
test/journal-posting
```

Do not commit directly to `main` or `develop`.

## 2. Day-One Setup

One repository owner creates and protects `main` and `develop`.

```powershell
git clone <repository-url>
cd nexus-erp
git switch main
git pull origin main
git switch -c develop
git push -u origin develop
```

On GitHub, protect `main` and `develop` with:

- Pull requests required
- At least one approving review
- No direct push
- Branch must be up to date
- CI checks required if available

## 3. Initial Team Branches

Each team member:

```powershell
git switch develop
git pull origin develop
git switch -c feature/short-feature-name
git push -u origin feature/short-feature-name
```

Break the initial work into small branches after setup. Do not keep one large branch open for many weeks.

## 4. Issue Creation

Before coding, create a GitHub issue containing:

- Goal
- Acceptance criteria
- Files or modules likely affected
- API or database dependencies
- Test steps
- Assigned team member

Use labels such as:

```text
frontend
backend
database
docs
bug
test
blocked
priority-high
```

One issue should generally result in one feature branch and one pull request.

## 5. Daily Sync

Start of day:

```powershell
git switch develop
git pull origin develop
git switch feature/your-feature
git pull origin develop
```

In the last command, Git merges/pulls `develop` into the active feature branch. Resolve conflicts early rather than at pull-request time.

Share:

- What will be completed today
- What is blocked
- Which files are being changed
- Which API contract is being used

## 6. Commit Conventions

Use short, action-oriented commit messages:

```text
Add PostgreSQL settings
Create customer model
Add sales invoice form
Fix debit/credit validation
Update database documentation
```

Avoid:

```text
changes
update
final
done
test
```

Commit complete units of work. Do not commit broken code simply to save it. Commit frequently enough that an accidental rollback is manageable.

## 7. Commit Size

Prefer one concern per commit:

- One model and migration
- One API endpoint
- One reusable component
- One validation fix
- One documentation section

Do not include secret files or generated build folders.

## 8. Pull Requests

Push the branch:

```powershell
git push -u origin feature/short-feature-name
```

Open a pull request with:

- `develop` as base
- Feature branch as comparison
- Clear title
- Summary
- Changes made
- Testing instructions
- Screenshots for UI changes
- Linked issue number

Example:

```text
Title: Add customer and supplier master data

Summary:
Adds BusinessPartner Django models and React CRUD screens.

Testing:
1. Run migrations.
2. Start both servers.
3. Open Master > Business Partners.
4. Create, edit, search, and deactivate a partner.

Closes #12
```

## 9. Pull Request Review

Before approval, the reviewer must:

- Read the code
- Check database/API contract use
- Run relevant tests
- Test the documented steps
- Check permissions and company isolation
- Check migrations and form validation
- Leave specific comments

The author must not merge their own pull request.

Pull request results:

- **Approve:** Ready to merge
- **Request changes:** Required fixes
- **Comment:** Questions or non-blocking suggestions

## 10. Merge Strategy

Use **Squash and merge** for one feature's pull request unless the team agrees to preserve individual commits.

The pull request title should remain useful after the branch is merged.

After merge:

```powershell
git switch develop
git pull origin develop
git branch -d feature/short-feature-name
git fetch --prune
```

Delete GitHub feature branches after merge.

## 11. Conflict Resolution

When Git reports conflict markers:

```text
<<<<<<< HEAD
=======
>>>>>>> branch-name
```

Resolve manually:

1. Open the file
2. Compare both versions
3. Keep or combine the correct code
4. Remove every conflict marker
5. Run relevant tests
6. Commit the resolved file
7. Push the branch

Never select “Resolve All” blindly.

## 12. Protecting Database Migrations

Only one person should create migrations for a given model change.

Before merging migration changes:

- Run migrations from an empty database
- Run migrations with existing development data
- Verify no migration dependencies are missing
- Never rename or delete an applied migration file
- Document any required manual data migration

## 13. Shared API Contracts

Frontend and backend developers must not change endpoint names or JSON fields without updating:

- `API_DOCUMENTATION.md`
- Backend serializer
- Frontend service
- Tests

The API contract owner must review contract-breaking changes.

## 14. Prohibited Content

Never commit:

- `.env`
- Database passwords
- Django secret keys
- Private keys
- Access tokens
- Personal customer or payment data
- Uploaded screenshots containing sensitive data

## 15. Release to Main

Before release:

1. Merge all approved features into `develop`
2. Run migrations from an empty database
3. Run backend and frontend test suites
4. Verify MVP acceptance criteria
5. Create a release branch

```powershell
git switch develop
git pull origin develop
git switch -c release/v1
git push -u origin release/v1
```

Open a pull request from `release/v1` to `main`, obtain approval, merge, and tag:

```powershell
git switch main
git pull origin main
git tag -a v1.0.0 -m "Nexus ERP v1.0.0"
git push origin v1.0.0
```

No feature branch should be merged directly into `main`.

## 16. Beginner Code-Review Checklist

- Does the code solve only the issue?
- Are names clear and consistent?
- Are Django and React inputs validated?
- Are API response fields consistent?
- Are database relationships correct?
- Is company isolation enforced?
- Are posted records protected?
- Are tests included?
- Did the author update relevant documentation?
