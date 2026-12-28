# ── Tracker

GH_LOGIN ?=

.PHONY: contributions streak longest-streak languages commits pull-requests issues weekly-commits yearly-contributions public-repositories followers follower-changes following organizations starred received-stars user-repositories dashboard update-docs profile-readme
contributions: ## Total GitHub contributions (last year and all time)
	@$(PRINT_BANNER) "Total contributions"
	@python3 -m tracker contributions $(if $(GH_LOGIN),--login $(GH_LOGIN),)

streak: ## Current GitHub contribution streak
	@$(PRINT_BANNER) "Current streak"
	@python3 -m tracker streak $(if $(GH_LOGIN),--login $(GH_LOGIN),)

longest-streak: ## Longest GitHub contribution streak
	@$(PRINT_BANNER) "Longest streak"
	@python3 -m tracker longest-streak $(if $(GH_LOGIN),--login $(GH_LOGIN),)

languages: ## Top GitHub languages by code size
	@$(PRINT_BANNER) "Top languages"
	@python3 -m tracker languages $(if $(GH_LOGIN),--login $(GH_LOGIN),)

commits: ## Total GitHub contribution commits (last year and all time)
	@$(PRINT_BANNER) "Total commits"
	@python3 -m tracker commits $(if $(GH_LOGIN),--login $(GH_LOGIN),)

pull-requests: ## Pull requests opened on GitHub
	@$(PRINT_BANNER) "Pull requests"
	@python3 -m tracker pull-requests $(if $(GH_LOGIN),--login $(GH_LOGIN),)

issues: ## Issues opened on GitHub
	@$(PRINT_BANNER) "Issues opened"
	@python3 -m tracker issues $(if $(GH_LOGIN),--login $(GH_LOGIN),)

weekly-commits: ## Contribution commits per week
	@$(PRINT_BANNER) "Commits per week"
	@python3 -m tracker weekly-commits $(if $(GH_LOGIN),--login $(GH_LOGIN),)

yearly-contributions: ## GitHub contributions per calendar year
	@$(PRINT_BANNER) "Contributions per year"
	@python3 -m tracker yearly-contributions $(if $(GH_LOGIN),--login $(GH_LOGIN),)

public-repositories: ## Public GitHub repositories owned by the user
	@$(PRINT_BANNER) "Public repositories"
	@python3 -m tracker public-repositories $(if $(GH_LOGIN),--login $(GH_LOGIN),)

followers: ## GitHub followers
	@$(PRINT_BANNER) "Followers"
	@python3 -m tracker followers $(if $(GH_LOGIN),--login $(GH_LOGIN),)

follower-changes: ## Who followed and unfollowed the user
	@$(PRINT_BANNER) "Follower changes"
	@python3 -m tracker follower-changes $(if $(GH_LOGIN),--login $(GH_LOGIN),)

following: ## Accounts the user follows
	@$(PRINT_BANNER) "Followed users"
	@python3 -m tracker following $(if $(GH_LOGIN),--login $(GH_LOGIN),)

organizations: ## Organizations the user belongs to
	@$(PRINT_BANNER) "Organizations"
	@python3 -m tracker organizations $(if $(GH_LOGIN),--login $(GH_LOGIN),)

starred: ## Repositories starred by the user
	@$(PRINT_BANNER) "Starred repositories"
	@python3 -m tracker starred $(if $(GH_LOGIN),--login $(GH_LOGIN),)

received-stars: ## Stars on the user's own repositories
	@$(PRINT_BANNER) "Received stars"
	@python3 -m tracker received-stars $(if $(GH_LOGIN),--login $(GH_LOGIN),)

user-repositories: ## Public repositories owned by the user
	@$(PRINT_BANNER) "User repositories"
	@python3 -m tracker user-repositories $(if $(GH_LOGIN),--login $(GH_LOGIN),)

collect-data: ## Collect all GitHub data and store it in the local database
	@$(PRINT_BANNER) "Collecting GitHub data"
	@$(MAKE) $(SILENT) contributions
	@$(MAKE) $(SILENT) streak
	@$(MAKE) $(SILENT) longest-streak
	@$(MAKE) $(SILENT) languages
	@$(MAKE) $(SILENT) commits
	@$(MAKE) $(SILENT) pull-requests
	@$(MAKE) $(SILENT) issues
	@$(MAKE) $(SILENT) weekly-commits
	@$(MAKE) $(SILENT) yearly-contributions
	@$(MAKE) $(SILENT) public-repositories
	@$(MAKE) $(SILENT) followers
	@$(MAKE) $(SILENT) follower-changes
	@$(MAKE) $(SILENT) following
	@$(MAKE) $(SILENT) organizations
	@$(MAKE) $(SILENT) starred
	@$(MAKE) $(SILENT) received-stars
	@$(MAKE) $(SILENT) user-repositories

update-docs: ## Collect GitHub data and update the docs site
	@$(PRINT_BANNER) "Updating docs site"
	@$(MAKE) $(SILENT) collect-data
	@python3 -c 'from tracker.dashboard import write_pages; write_pages()'

dashboard: ## Local page of the stored GitHub snapshots
	@$(PRINT_BANNER) "Dashboard"
	@python3 -m tracker dashboard $(if $(GH_LOGIN),--login $(GH_LOGIN),)

profile-readme: ## Markdown summary for the GitHub profile README
	@$(PRINT_BANNER) "Profile README"
	@python3 -c 'from tracker.dashboard import write_pages; write_pages()'
	@cat docs/profile.md
	@$(PRINT_SUCCESS) "Profile README updated"
