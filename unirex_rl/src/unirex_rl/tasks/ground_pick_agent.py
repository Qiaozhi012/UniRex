"""Frozen UniRex ground_pick agent settings."""

from mjlab.rl.config import RslRlModelCfg as config_RslRlModelCfg
from mjlab.rl.config import RslRlOnPolicyRunnerCfg as config_RslRlOnPolicyRunnerCfg
from unirex_rl.tasks.symmetry import PpoWithSymmetryCfg as symmetry_PpoWithSymmetryCfg


def make_cfg():
    return config_RslRlOnPolicyRunnerCfg(
        seed=42,
        num_steps_per_env=24,
        max_iterations=5000,
        obs_groups={'actor': ('actor',), 'critic': ('critic',)},
        save_interval=250,
        experiment_name='unirex_ground_pick',
        run_name='',
        logger='tensorboard',
        wandb_project='unirex_rl',
        wandb_tags=(),
        resume=False,
        load_run='.*',
        load_checkpoint='model_.*.pt',
        clip_actions=None,
        upload_model=False,
        class_name='OnPolicyRunner',
        actor=config_RslRlModelCfg(
            hidden_dims=(512, 256, 128),
            activation='elu',
            obs_normalization=True,
            cnn_cfg=None,
            distribution_cfg={'class_name': 'GaussianDistribution', 'init_std': 1.0, 'std_type': 'scalar'},
            rnn_type=None,
            rnn_hidden_dim=256,
            rnn_num_layers=1,
            class_name='MLPModel',
        ),
        critic=config_RslRlModelCfg(
            hidden_dims=(512, 256, 128),
            activation='elu',
            obs_normalization=True,
            cnn_cfg=None,
            distribution_cfg=None,
            rnn_type=None,
            rnn_hidden_dim=256,
            rnn_num_layers=1,
            class_name='MLPModel',
        ),
        algorithm=symmetry_PpoWithSymmetryCfg(
            num_learning_epochs=5,
            num_mini_batches=4,
            learning_rate=0.001,
            schedule='adaptive',
            gamma=0.99,
            lam=0.95,
            entropy_coef=0.01,
            desired_kl=0.01,
            max_grad_norm=1.0,
            value_loss_coef=1.0,
            use_clipped_value_loss=True,
            clip_param=0.2,
            normalize_advantage_per_mini_batch=False,
            optimizer='adam',
            share_cnn_encoders=False,
            class_name='PPO',
            symmetry_cfg=None,
        ),
    )
