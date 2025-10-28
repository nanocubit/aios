"""
TAO Integration Example

Пример использования TAO интеграции в AIOS.
"""

import asyncio
import logging
import os
import sys
from datetime import datetime
from pathlib import Path

# Добавление пути к AIOS
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from aios.integration.tao_integration import AIOSTAOIntegration
from aios.monitoring.tao_metrics import TAOMetrics

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

async def main():
    """Основная функция примера"""
    
    print("🤖 AIOS TAO Integration Example")
    print("=" * 40)
    
    # Инициализация TAO интеграции
    tao_integration = AIOSTAOIntegration()
    await tao_integration.initialize()
    
    # Инициализация метрик
    metrics = TAOMetrics()
    
    try:
        # Пример 1: Обучение модели
        print("\n📚 Example 1: Training a Model")
        print("-" * 30)
        
        training_result = await tao_integration.train_model(
            dataset_path="/data/coco_dataset",
            model_architecture="resnet",
            hyperparameters={
                "epochs": 10,
                "batch_size": 16,
                "learning_rate": 0.001
            }
        )
        
        print(f"✅ Training started!")
        print(f"   Task ID: {training_result['task_id']}")
        print(f"   TAO Job ID: {training_result['tao_job_id']}")
        
        # Ожидание завершения обучения
        print("\n⏳ Waiting for training to complete...")
        training_complete = False
        max_wait_time = 300  # 5 минут
        wait_time = 0
        
        while not training_complete and wait_time < max_wait_time:
            await asyncio.sleep(10)
            wait_time += 10
            
            status = await tao_integration.get_training_status(training_result['task_id'])
            print(f"   Status: {status['status']}")
            
            if status['status'] in ['completed', 'failed']:
                training_complete = True
                
                if status['status'] == 'completed':
                    print("✅ Training completed successfully!")
                    metrics.record_training_completion(
                        task_id=training_result['task_id'],
                        duration=status.get('duration', 0),
                        accuracy=status.get('metrics', {}).get('accuracy', 0.0),
                        final_loss=status.get('metrics', {}).get('loss', 0.0)
                    )
                else:
                    print("❌ Training failed!")
                    metrics.record_training_failure(
                        task_id=training_result['task_id'],
                        error_type="training_failed",
                        error_message=status.get('error', 'Unknown error')
                    )
        
        # Пример 2: Оптимизация модели
        if training_complete and status['status'] == 'completed':
            print("\n⚡ Example 2: Optimizing the Model")
            print("-" * 35)
            
            model_path = f"/models/{training_result['task_id']}/best_model.pth"
            
            optimization_result = await tao_integration.optimize_model(
                model_path=model_path,
                optimization_method="pruning",
                pruning_ratio=0.3
            )
            
            print(f"✅ Optimization started!")
            print(f"   Task ID: {optimization_result['task_id']}")
            print(f"   TAO Job ID: {optimization_result['tao_job_id']}")
            
            # Ожидание завершения оптимизации
            print("\n⏳ Waiting for optimization to complete...")
            optimization_complete = False
            wait_time = 0
            
            while not optimization_complete and wait_time < 180:  # 3 минуты
                await asyncio.sleep(5)
                wait_time += 5
                
                opt_status = await tao_integration.get_task_status(optimization_result['task_id'])
                print(f"   Status: {opt_status['status']}")
                
                if opt_status['status'] in ['completed', 'failed']:
                    optimization_complete = True
                    
                    if opt_status['status'] == 'completed':
                        print("✅ Optimization completed successfully!")
                        metrics.record_optimization_completion(
                            task_id=optimization_result['task_id'],
                            model_architecture="resnet",
                            optimization_method="pruning",
                            size_before=opt_status.get('metrics', {}).get('size_before', 0),
                            size_after=opt_status.get('metrics', {}).get('size_after', 0)
                        )
                    else:
                        print("❌ Optimization failed!")
            
            # Пример 3: Экспорт модели
            if optimization_complete and opt_status['status'] == 'completed':
                print("\n📦 Example 3: Exporting the Model")
                print("-" * 32)
                
                optimized_model_path = f"/models/{optimization_result['task_id']}/optimized_model.pth"
                
                export_result = await tao_integration.export_model(
                    model_path=optimized_model_path,
                    export_format="tensorrt",
                    target_device="jetson"
                )
                
                print(f"✅ Export started!")
                print(f"   Task ID: {export_result['task_id']}")
                print(f"   TAO Job ID: {export_result['tao_job_id']}")
                
                # Ожидание завершения экспорта
                print("\n⏳ Waiting for export to complete...")
                export_complete = False
                wait_time = 0
                
                while not export_complete and wait_time < 120:  # 2 минуты
                    await asyncio.sleep(5)
                    wait_time += 5
                    
                    exp_status = await tao_integration.get_task_status(export_result['task_id'])
                    print(f"   Status: {exp_status['status']}")
                    
                    if exp_status['status'] in ['completed', 'failed']:
                        export_complete = True
                        
                        if exp_status['status'] == 'completed':
                            print("✅ Export completed successfully!")
                            metrics.record_export_completion(
                                task_id=export_result['task_id'],
                                model_architecture="resnet",
                                export_format="tensorrt",
                                target_device="jetson",
                                duration=exp_status.get('duration', 0)
                            )
                        else:
                            print("❌ Export failed!")
                
                # Пример 4: Интеграция с DeepStream
                if export_complete and exp_status['status'] == 'completed':
                    print("\n🎬 Example 4: DeepStream Integration")
                    print("-" * 38)
                    
                    exported_model_path = f"/models/{export_result['task_id']}/model.trt"
                    
                    stream_config = {
                        "streams": [
                            {
                                "type": "rtsp",
                                "uri": "rtsp://camera1:554/stream",
                                "num_sources": 1
                            }
                        ],
                        "batch_size": 1,
                        "output_type": "kafka",
                        "kafka_topic": "aios_analytics"
                    }
                    
                    deepstream_result = await tao_integration.integrate_with_deepstream(
                        model_path=exported_model_path,
                        stream_config=stream_config
                    )
                    
                    print(f"✅ DeepStream integration started!")
                    print(f"   Task ID: {deepstream_result['task_id']}")
                    print(f"   TAO Job ID: {deepstream_result['tao_job_id']}")
        
        # Пример 5: Получение списка доступных моделей
        print("\n📋 Example 5: Listing Available Models")
        print("-" * 37)
        
        models = await tao_integration.list_available_models()
        print(f"Found {len(models)} available models:")
        
        for model in models[:5]:  # Показываем первые 5
            print(f"   - {model['name']}")
            print(f"     Architecture: {model.get('architecture', 'Unknown')}")
            print(f"     Tasks: {', '.join(model.get('supported_tasks', []))}")
        
        # Пример 6: Получение информации о модели
        if models:
            print("\n🔍 Example 6: Getting Model Information")
            print("-" * 40)
            
            first_model = models[0]['name']
            model_info = await tao_integration.get_model_info(first_model)
            
            print(f"Model: {model_info.get('name', 'Unknown')}")
            print(f"Architecture: {model_info.get('architecture', 'Unknown')}")
            print(f"Description: {model_info.get('description', 'No description')}")
            print(f"Input size: {model_info.get('input_size', 'Unknown')}")
            print(f"Number of classes: {model_info.get('num_classes', 'Unknown')}")
        
        # Пример 7: Получение статуса системы
        print("\n📊 Example 7: System Status")
        print("-" * 26)
        
        system_status = await tao_integration.get_status()
        print(f"TAO Integration Status:")
        print(f"   Initialized: {system_status['initialized']}")
        print(f"   API URL: {system_status['tao_api_url']}")
        print(f"   Active tasks: {system_status['active_tasks']}")
        
        print("\nTask types:")
        for task_type, count in system_status['task_types'].items():
            print(f"   {task_type}: {count}")
        
        # Пример 8: Метрики
        print("\n📈 Example 8: Metrics Summary")
        print("-" * 30)
        
        metrics_summary = metrics.get_summary_stats()
        print(f"Total tasks: {metrics_summary['total_tasks']}")
        print(f"Active tasks: {metrics_summary['active_tasks']}")
        print(f"Completed tasks: {metrics_summary['completed_tasks']}")
        print(f"Failed tasks: {metrics_summary['failed_tasks']}")
        print(f"Success rate: {metrics_summary['success_rate']:.2%}")
        print(f"Average accuracy: {metrics_summary['average_accuracy']:.4f}")
        print(f"Average training duration: {metrics_summary['average_training_duration']:.1f}s")
        
        print("\n✅ All examples completed successfully!")
        
    except Exception as e:
        logger.error(f"Error in example: {str(e)}")
        print(f"\n❌ Error: {str(e)}")
    
    finally:
        # Очистка
        await tao_integration.cleanup()
        print("\n🧹 Cleanup completed")

if __name__ == "__main__":
    # Запуск примера
    asyncio.run(main())