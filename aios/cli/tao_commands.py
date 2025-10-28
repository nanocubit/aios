"""
TAO CLI Commands

Команды интерфейса командной строки для TAO Toolkit интеграции.
"""

import click
import asyncio
import json
import logging
from typing import Optional, Dict, Any
from datetime import datetime
import os
import sys

# Добавление пути к AIOS
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from aios.integration.tao_integration import AIOSTAOIntegration
from aios.monitoring.tao_metrics import TAOMetrics

logger = logging.getLogger(__name__)

# Глобальные переменные для CLI
tao_integration = None
tao_metrics = None

def setup_logging(verbose: bool = False):
    """Настройка логирования"""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

async def init_tao_integration():
    """Инициализация TAO интеграции"""
    global tao_integration, tao_metrics
    
    if not tao_integration:
        tao_integration = AIOSTAOIntegration()
        await tao_integration.initialize()
        
        tao_metrics = TAOMetrics()

@click.group()
@click.option('--verbose', '-v', is_flag=True, help='Verbose output')
@click.pass_context
def cli(ctx, verbose):
    """AIOS TAO Toolkit CLI"""
    setup_logging(verbose)
    ctx.ensure_object(dict)
    ctx.obj['verbose'] = verbose

@cli.group()
def train():
    """Команды для обучения моделей"""
    pass

@train.command()
@click.argument('dataset_path')
@click.argument('model_architecture')
@click.option('--epochs', '-e', default=100, help='Number of training epochs')
@click.option('--batch-size', '-b', default=32, help='Batch size')
@click.option('--learning-rate', '-lr', default=0.001, help='Learning rate')
@click.option('--pretrained', '-p', help='Path to pretrained model')
@click.option('--output', '-o', help='Output directory')
@click.pass_context
async def start(ctx, dataset_path, model_architecture, epochs, batch_size, 
               learning_rate, pretrained, output):
    """Запуск обучения модели"""
    
    await init_tao_integration()
    
    hyperparameters = {
        'epochs': epochs,
        'batch_size': batch_size,
        'learning_rate': learning_rate
    }
    
    try:
        result = await tao_integration.train_model(
            dataset_path=dataset_path,
            model_architecture=model_architecture,
            hyperparameters=hyperparameters,
            pretrained_model=pretrained
        )
        
        click.echo(f"✅ Training started successfully!")
        click.echo(f"Task ID: {result['task_id']}")
        click.echo(f"TAO Job ID: {result['tao_job_id']}")
        
        if result.get('estimated_duration'):
            click.echo(f"Estimated duration: {result['estimated_duration']} seconds")
        
        # Сохранение ID задачи для последующего использования
        with open('.tao_last_task', 'w') as f:
            f.write(result['task_id'])
        
    except Exception as e:
        click.echo(f"❌ Error starting training: {e}", err=True)
        sys.exit(1)

@train.command()
@click.option('--task-id', '-t', help='Task ID to check')
def status(task_id):
    """Проверка статуса обучения"""
    
    if not task_id:
        # Попытка прочитать из файла
        try:
            with open('.tao_last_task', 'r') as f:
                task_id = f.read().strip()
        except FileNotFoundError:
            click.echo("❌ No task ID provided and no previous task found", err=True)
            sys.exit(1)
    
    async def check_status():
        await init_tao_integration()
        
        try:
            result = await tao_integration.get_training_status(task_id)
            
            click.echo(f"Task ID: {result['task_id']}")
            click.echo(f"Status: {result['status']}")
            
            if 'progress' in result:
                progress = result['progress']
                click.echo(f"Progress: {progress.get('percentage', 0):.1f}%")
                click.echo(f"Current epoch: {progress.get('current_epoch', 0)}")
                click.echo(f"Total epochs: {progress.get('total_epochs', 0)}")
            
            if 'metrics' in result:
                metrics = result['metrics']
                if 'loss' in metrics:
                    click.echo(f"Loss: {metrics['loss']:.4f}")
                if 'accuracy' in metrics:
                    click.echo(f"Accuracy: {metrics['accuracy']:.4f}")
            
        except Exception as e:
            click.echo(f"❌ Error checking status: {e}", err=True)
            sys.exit(1)
    
    asyncio.run(check_status())

@cli.group()
def optimize():
    """Команды для оптимизации моделей"""
    pass

@optimize.command()
@click.argument('model_path')
@click.option('--method', '-m', default='pruning', help='Optimization method')
@click.option('--ratio', '-r', default=0.3, help='Pruning ratio')
@click.option('--output', '-o', help='Output directory')
@click.pass_context
async def model(ctx, model_path, method, ratio, output):
    """Оптимизация модели"""
    
    await init_tao_integration()
    
    try:
        result = await tao_integration.optimize_model(
            model_path=model_path,
            optimization_method=method,
            pruning_ratio=ratio
        )
        
        click.echo(f"✅ Optimization started successfully!")
        click.echo(f"Task ID: {result['task_id']}")
        click.echo(f"TAO Job ID: {result['tao_job_id']}")
        
        # Сохранение ID задачи
        with open('.tao_last_task', 'w') as f:
            f.write(result['task_id'])
        
    except Exception as e:
        click.echo(f"❌ Error starting optimization: {e}", err=True)
        sys.exit(1)

@cli.group()
def export():
    """Команды для экспорта моделей"""
    pass

@export.command()
@click.argument('model_path')
@click.option('--format', '-f', default='tensorrt', help='Export format')
@click.option('--device', '-d', default='jetson', help='Target device')
@click.option('--precision', '-p', default='fp16', help='Precision')
@click.option('--output', '-o', help='Output directory')
@click.pass_context
async def model(ctx, model_path, format, device, precision, output):
    """Экспорт модели"""
    
    await init_tao_integration()
    
    try:
        result = await tao_integration.export_model(
            model_path=model_path,
            export_format=format,
            target_device=device
        )
        
        click.echo(f"✅ Export started successfully!")
        click.echo(f"Task ID: {result['task_id']}")
        click.echo(f"TAO Job ID: {result['tao_job_id']}")
        
        # Сохранение ID задачи
        with open('.tao_last_task', 'w') as f:
            f.write(result['task_id'])
        
    except Exception as e:
        click.echo(f"❌ Error starting export: {e}", err=True)
        sys.exit(1)

@cli.group()
def deepstream():
    """Команды для интеграции с DeepStream"""
    pass

@deepstream.command()
@click.argument('model_path')
@click.option('--streams', '-s', help='Stream configuration JSON')
@click.option('--output', '-o', help='Output directory')
@click.pass_context
async def integrate(ctx, model_path, streams, output):
    """Интеграция модели с DeepStream"""
    
    await init_tao_integration()
    
    # Загрузка конфигурации потоков
    stream_config = {}
    if streams:
        if streams.endswith('.json'):
            with open(streams, 'r') as f:
                stream_config = json.load(f)
        else:
            stream_config = json.loads(streams)
    else:
        # Конфигурация по умолчанию
        stream_config = {
            "streams": [{"uri": "file:///tmp/test_video.mp4"}],
            "batch_size": 1,
            "output_type": "kafka"
        }
    
    try:
        result = await tao_integration.integrate_with_deepstream(
            model_path=model_path,
            stream_config=stream_config
        )
        
        click.echo(f"✅ DeepStream integration started successfully!")
        click.echo(f"Task ID: {result['task_id']}")
        click.echo(f"TAO Job ID: {result['tao_job_id']}")
        
        # Сохранение ID задачи
        with open('.tao_last_task', 'w') as f:
            f.write(result['task_id'])
        
    except Exception as e:
        click.echo(f"❌ Error starting DeepStream integration: {e}", err=True)
        sys.exit(1)

@cli.command()
@click.option('--task-id', '-t', help='Task ID to cancel')
def cancel(task_id):
    """Отмена задачи"""
    
    if not task_id:
        # Попытка прочитать из файла
        try:
            with open('.tao_last_task', 'r') as f:
                task_id = f.read().strip()
        except FileNotFoundError:
            click.echo("❌ No task ID provided and no previous task found", err=True)
            sys.exit(1)
    
    async def cancel_task():
        await init_tao_integration()
        
        try:
            result = await tao_integration.cancel_task(task_id)
            
            click.echo(f"✅ Task {result['task_id']} cancelled successfully!")
            click.echo(f"Cancelled at: {result['cancelled_at']}")
            
        except Exception as e:
            click.echo(f"❌ Error cancelling task: {e}", err=True)
            sys.exit(1)
    
    asyncio.run(cancel_task())

@cli.group()
def models():
    """Команды для управления моделями"""
    pass

@models.command()
def list():
    """Список доступных моделей"""
    
    async def list_models():
        await init_tao_integration()
        
        try:
            models = await tao_integration.list_available_models()
            
            if not models:
                click.echo("No models found")
                return
            
            click.echo("Available models:")
            for model in models:
                click.echo(f"  - {model['name']}")
                click.echo(f"    Architecture: {model.get('architecture', 'Unknown')}")
                click.echo(f"    Description: {model.get('description', 'No description')}")
                click.echo(f"    Supported tasks: {', '.join(model.get('supported_tasks', []))}")
                click.echo()
        
        except Exception as e:
            click.echo(f"❌ Error listing models: {e}", err=True)
            sys.exit(1)
    
    asyncio.run(list_models())

@models.command()
@click.argument('model_name')
def info(model_name):
    """Информация о модели"""
    
    async def get_model_info():
        await init_tao_integration()
        
        try:
            model_info = await tao_integration.get_model_info(model_name)
            
            if not model_info:
                click.echo(f"Model '{model_name}' not found")
                return
            
            click.echo(f"Model: {model_info['name']}")
            click.echo(f"Architecture: {model_info.get('architecture', 'Unknown')}")
            click.echo(f"Description: {model_info.get('description', 'No description')}")
            click.echo(f"Supported tasks: {', '.join(model_info.get('supported_tasks', []))}")
            click.echo(f"Input size: {model_info.get('input_size', 'Unknown')}")
            click.echo(f"Number of classes: {model_info.get('num_classes', 'Unknown')}")
            
            if 'hyperparameters' in model_info:
                click.echo("Default hyperparameters:")
                for param, value in model_info['hyperparameters'].items():
                    click.echo(f"  {param}: {value}")
        
        except Exception as e:
            click.echo(f"❌ Error getting model info: {e}", err=True)
            sys.exit(1)
    
    asyncio.run(get_model_info())

@cli.command()
def status():
    """Статус TAO интеграции"""
    
    async def get_status():
        await init_tao_integration()
        
        try:
            status = await tao_integration.get_status()
            
            click.echo("TAO Integration Status:")
            click.echo(f"  Initialized: {status['initialized']}")
            click.echo(f"  API URL: {status['tao_api_url']}")
            click.echo(f"  Active tasks: {status['active_tasks']}")
            
            click.echo("Task types:")
            for task_type, count in status['task_types'].items():
                click.echo(f"  {task_type}: {count}")
        
        except Exception as e:
            click.echo(f"❌ Error getting status: {e}", err=True)
            sys.exit(1)
    
    asyncio.run(get_status())

@cli.group()
def metrics():
    """Команды для работы с метриками"""
    pass

@metrics.command()
@click.option('--format', '-f', default='table', type=click.Choice(['table', 'json']), help='Output format')
def show(format):
    """Показать метрики"""
    
    async def show_metrics():
        await init_tao_integration()
        
        try:
            if tao_metrics:
                stats = tao_metrics.get_summary_stats()
                
                if format == 'json':
                    click.echo(json.dumps(stats, indent=2))
                else:
                    click.echo("TAO Metrics Summary:")
                    click.echo(f"  Total tasks: {stats['total_tasks']}")
                    click.echo(f"  Active tasks: {stats['active_tasks']}")
                    click.echo(f"  Completed tasks: {stats['completed_tasks']}")
                    click.echo(f"  Failed tasks: {stats['failed_tasks']}")
                    click.echo(f"  Success rate: {stats['success_rate']:.2%}")
                    click.echo(f"  Average accuracy: {stats['average_accuracy']:.4f}")
                    click.echo(f"  Average training duration: {stats['average_training_duration']:.1f}s")
                    click.echo(f"  Prometheus enabled: {stats['prometheus_enabled']}")
            else:
                click.echo("Metrics not available")
        
        except Exception as e:
            click.echo(f"❌ Error getting metrics: {e}", err=True)
            sys.exit(1)
    
    asyncio.run(show_metrics())

@metrics.command()
@click.option('--hours', '-h', default=24, help='Hours to keep completed tasks')
def cleanup(hours):
    """Очистка старых метрик"""
    
    async def cleanup_metrics():
        await init_tao_integration()
        
        try:
            if tao_metrics:
                tao_metrics.clear_completed_tasks(older_than_hours=hours)
                click.echo(f"✅ Cleaned up completed tasks older than {hours} hours")
            else:
                click.echo("Metrics not available")
        
        except Exception as e:
            click.echo(f"❌ Error cleaning up metrics: {e}", err=True)
            sys.exit(1)
    
    asyncio.run(cleanup_metrics())

@cli.command()
def version():
    """Версия TAO CLI"""
    click.echo("AIOS TAO CLI v1.0.0")

if __name__ == '__main__':
    cli()