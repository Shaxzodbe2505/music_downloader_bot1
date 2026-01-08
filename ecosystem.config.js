module.exports = {
  apps: [{
    name: "my_bot",
    script: "./bot/main.py",
    interpreter: "./venv/bin/python3",
    cwd: "/root/music_downloader_bot1",
    env: {
      PYTHONPATH: ".",
    },
    // Automatically load .env file
    env_file: ".env",
    // Restart settings
    autorestart: true,
    watch: false,
    max_memory_restart: "500M",
    // Logging
    error_file: "logs/pm2-error.log",
    out_file: "logs/pm2-out.log",
    log_date_format: "YYYY-MM-DD HH:mm:ss",
  }]
};
