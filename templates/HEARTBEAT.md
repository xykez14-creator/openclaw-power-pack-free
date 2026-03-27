# HEARTBEAT.md

# Keep this file empty (or with only comments) to skip heartbeat API calls.

# Add tasks below when you want the agent to check something periodically.
# The agent will read this file on each heartbeat and act on any listed tasks.

## Daily Memory Consolidation Check
- After 2:05 AM Manila, verify that consolidation ran:
  - Check `/home/<user>/life/consolidation-cron.log` for today's completion
  - If not run or failed, run consolidation manually
  - If succeeded, check `/home/<user>/life/daily-notes/` for today's note exists
  - If note missing, prompt to create it

## OpenClaw Memory Index
- After consolidating daily notes, consider running `openclaw gateway restart` to refresh memory index (file changes detection may auto-reload, but restart ensures)

## Heartbeat Response
- If nothing needs attention, reply `HEARTBEAT_OK`
- Otherwise, respond with the alert text only

---

## Custom Health Checks (Optional)

# Uncomment and customize:

# - Daily model scanner status check
#   - Check logs for failures
#   - Restart if stuck

# - Disk usage > 90% alert
#   - df -h, parse output
#   - Send notification

# - Service status checks
#   - systemctl is-active for critical services
#   - Restart if failed

---

*This template is part of openclaw-power-pack. Adjust paths and times to your environment.*
