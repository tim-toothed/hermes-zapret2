# Hermes zapret2 plugin

Hermes-плагин для установки, обновления, проверки и отката [bol-van/zapret2](https://github.com/bol-van/zapret2) на Linux.

## Установка

```bash
hermes plugins install tim-toothed/hermes-zapret2
hermes plugins enable zapret2
```

## Команды

```bash
hermes zapret2 status
hermes zapret2 install
hermes zapret2 update
hermes zapret2 rollback
```

Команды `install`, `update` и `rollback` запускаются из root-сессии. `status` работает без повышения прав.

`install` ставит зависимости и zapret2 только при его отсутствии. Если бинарник уже существует, команда возвращает `already-installed` и ничего не заменяет.

`update` собирает актуальный `origin/master` во временном каталоге. Рабочий бинарник и `/opt/zapret2` заменяются только после успешной сборки и запуска нового `nfqws2`. Активные systemd-сервисы с `zapret` в имени перезапускаются после успешной замены. Предыдущий бинарник и дерево исходников сохраняются для одного отката.

Плагин не создаёт nftables/iptables rules, NFQUEUE hooks или systemd-сервисы. Встроенный skill отвечает за диагностику и подбор стратегий.

## Поддержка

- Linux с `apt-get` или `dnf`
- Hermes Agent 1.0.0+
- официальный upstream: `https://github.com/bol-van/zapret2.git`

## Риски и внешние действия

Плагин запускает Git, пакетный менеджер, компилятор, `systemctl` и загружает исходники только из официального upstream zapret2. Учётные данные, телеметрия и фоновые процессы не используются.