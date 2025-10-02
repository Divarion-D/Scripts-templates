import argparse
import json
import os
import configparser
from typing import Dict, Any, Optional


def load_config(
    default_config: Dict[str, Any],
    config_file_path: Optional[str] = None,
    env_prefix: str = "APP_",
) -> Dict[str, Any]:
    """
    Загружает конфигурацию из нескольких источников с приоритетом:
    Аргументы командной строки > Переменные окружения > Файл конфигурации > Значения по умолчанию

    :param default_config: Словарь с значениями по умолчанию
    :param config_file_path: Путь к файлу конфигурации (JSON/INI)
    :param env_prefix: Префикс для переменных окружения
    :return: Объединенный словарь конфигурации
    """
    config = default_config.copy()

    # 1. Загрузка из файла конфигурации
    if config_file_path and os.path.exists(config_file_path):
        try:
            if config_file_path.endswith(".json"):
                with open(config_file_path, "r") as f:
                    file_config = json.load(f)
                # Обновляем конфиг, добавляя новые ключи из файла
                for key, value in file_config.items():
                    if key in config:
                        # Если ключ уже есть, сохраняем его тип из default_config
                        if isinstance(config[key], bool):
                            config[key] = str(value).lower() in (
                                "true",
                                "1",
                                "yes",
                                "y",
                                "on",
                            )
                        elif isinstance(config[key], int):
                            config[key] = int(value)
                        elif isinstance(config[key], float):
                            config[key] = float(value)
                        else:
                            config[key] = value
                    else:
                        # Новый ключ из файла конфигурации
                        config[key] = value

            elif config_file_path.endswith(".ini"):
                parser = configparser.ConfigParser()
                parser.read(config_file_path)
                file_config = {}
                for section in parser.sections():
                    for k, v in parser[section].items():
                        # Преобразуем типы для INI файлов
                        if k in config:
                            if isinstance(config[k], bool):
                                file_config[k] = v.lower() in (
                                    "true",
                                    "1",
                                    "yes",
                                    "y",
                                    "on",
                                )
                            elif isinstance(config[k], int):
                                file_config[k] = int(v)
                            elif isinstance(config[k], float):
                                file_config[k] = float(v)
                            else:
                                file_config[k] = v
                        else:
                            file_config[k] = v

                # Обновляем конфиг
                for key, value in file_config.items():
                    config[key] = value

            print(f"✅ Загружена конфигурация из файла: {config_file_path}")
        except Exception as e:
            print(f"⚠️ Ошибка загрузки конфиг-файла: {e}")

    # 2. Загрузка из переменных окружения
    for key in list(config.keys()):
        env_var = f"{env_prefix}{key.upper()}"
        if env_var in os.environ:
            # Автоматическое преобразование типов
            value = os.environ[env_var]
            if isinstance(config[key], bool):
                # Обработка булевых значений
                config[key] = value.lower() in ("true", "1", "yes", "y", "on")
            elif isinstance(config[key], int):
                config[key] = int(value)
            elif isinstance(config[key], float):
                config[key] = float(value)
            else:
                config[key] = value

    # 3. Загрузка из аргументов командной строки
    parser = argparse.ArgumentParser()
    for key, value in config.items():
        arg_name = f"--{key.replace('_', '-')}"
        if isinstance(value, bool):
            # Булевы флаги
            parser.add_argument(
                arg_name,
                action=f"store_{str(not value).lower()}",
                dest=key,
                default=config[key],  # Используем текущее значение из config
            )
        else:
            parser.add_argument(
                arg_name, type=type(value), default=config[key], dest=key
            )

    args = parser.parse_args()

    # Обновляем только те значения, которые были переданы через аргументы
    for key in config.keys():
        arg_value = getattr(args, key)
        if arg_value != config[key]:  # Если значение изменилось
            config[key] = arg_value

    return config


if __name__ == "__main__":
    DEFAULT_CONFIG = {
        "required1": "required_config_1",
        "required2": "required_config_2",
        "config3": False,
        "config4": 1234,
    }

    # Load configuration
    config = load_config(
        default_config=DEFAULT_CONFIG,
        config_file_path="example.ini",
        env_prefix="CONFIG_",
    )

    # Validate configuration
    required_keys = ["required1", "required2"]
    missing_keys = [key for key in required_keys if not config.get(key)]
    if missing_keys:
        raise ValueError(f"Missing required configuration: {', '.join(missing_keys)}")

    print("Final configuration:")
    for key, value in config.items():
        print(f"  {key}: {value} (type: {type(value).__name__})")
