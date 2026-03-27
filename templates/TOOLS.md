# TOOLS.md - Local Notes

Skills define _how_ tools work. This file is for _your_ specifics — environment-specific configuration.

## What Goes Here

- Camera names and locations
- SSH hosts and aliases
- Preferred voices for TTS
- Speaker/room names
- Device nicknames
- API credentials (routers, services)
- Personal IDs (Telegram, etc.)

## Examples

```markdown
### Routers

- **Home Router** → 192.168.1.1
  - Username: admin
  - Password: <your-password>
  - API: <document your router's API endpoints here>

### SSH

- home-server → 192.168.1.100, user: admin

### Telegram

- **User ID:** `<YOUR_TELEGRAM_CHAT_ID>` (numeric chat ID for notifications)
```

## Your Configurations

### Routers

- **<Router Model>** → 192.168.1.1 or 192.168.100.1
  - Username: 
  - Password: 
  - API pattern: (JSON endpoints, form auth, etc.)
  - Login flow: 
  - Key endpoints: 
  - Firmware: 
  - WAN: 

### X11 / KDE Input (if applicable)

- Touchpad config: `~/.config/xorg.conf.d/40-libinput.conf`
  - Tapping enabled: yes/no
  - Two-finger scroll: yes/no
  - Natural scrolling: yes/no
  - Disable-while-typing: yes/no

### Telegram

- **User ID:** `<YOUR_TELEGRAM_CHAT_ID>` (numeric, not username)
  - Use for OpenClaw notifications
  - Format: numeric ID only

### Custom Scripts

- `weekly-system-maintenance.sh` — system cleanup
- `weekly-openclaw-maintenance.sh` — OpenClaw security/health audit
- `watchdog-cos.sh` — COS availability monitor
- `anime-fetch-wrapper.py` — external feed fetcher
- `security-scan-wrapper.py` — project security scanner

### Notes

- Update this file whenever you add/change local tools or credentials.
- Never commit passwords to version control.
- Keep layman's explanations for future you.

---

*This template is part of openclaw-power-pack. Replace placeholders and add your own tools.*
