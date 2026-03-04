# Привязка стабильной ссылки к GitHub

Текущий туннель удобен для быстрых тестов, но не даёт постоянной ссылки. Для стабильной ссылки используем деплой из GitHub на Render.

## 1) Инициализировать git и залить в GitHub

```bash
cd /Users/bogdankodzoev/Documents/космос/сайт/ozon-unit-economics
git init
git add .
git commit -m "Initial OZON unit economics calculator"
git branch -M main
git remote add origin <YOUR_GITHUB_REPO_URL>
git push -u origin main
```

## 2) Подключить репозиторий в Render

1. Открыть [https://render.com](https://render.com)
2. New + -> Blueprint
3. Выбрать GitHub-репозиторий `ozon-unit-economics`
4. Render прочитает `render.yaml` и поднимет web service

## 3) Результат

- Получишь постоянную ссылку вида `https://ozon-unit-economics.onrender.com`
- При новых пушах в GitHub деплой будет обновляться автоматически

## Файлы для деплоя уже добавлены

- `.gitignore`
- `render.yaml`
- `src/server.py` (читает `HOST/PORT` из окружения)
