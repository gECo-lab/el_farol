from EcoSimpy import DiscreteEventAgent
from .el_farol_bar_action_set import Strategy, RandomPlay, LikeCrowded, LikeSixtyPercent, MeanStrategy, TrendStrategy, ContrarianStrategy, GrudgerStrategy, FOMOStrategy, ReactiveStrategy
import random

class Player(DiscreteEventAgent):

    # classe da estratégia usada pelo jogador (especializada pelas subclasses)
    strategy_class = Strategy

    def __init__(self, 
                 simulation, 
                 scenario,
                 agent_number, 
                 agent_def
                ):

        super().__init__(simulation,
                         scenario,
                         agent_number,
                         agent_def
                        )
        self.space = self.spaces["EFBGame"]
        
        # quantidade máxima de memória
        self.memory_recall = 10

        self.reset_state()


    def set_active_scenario(self, a_scenario):
        """ O EcoSimpy chama este método no início de cada cenário e, quando
            reset_each_run é true no scenarios.json, no início de cada run
            (depois de iniciar a semente do run). O estado é reiniciado aqui,
            antes do primeiro step: assim um run sorteia os mesmos números
            qualquer que seja o run anterior, e dá o mesmo resultado em série
            ou em paralelo (Simulation.execute_simulation(parallel_runs=N)).

            Contrato da execução em threads (EventSchedule, execution
            "threads"): no step o jogador só lê o estado compartilhado (o
            espaço EFBGame) e só escreve no seu próprio estado. O espaço lê as
            jogadas e avisa a frequência aos agentes no tick dos espaços, que
            roda na thread principal depois de todos os agentes. """
        super().set_active_scenario(a_scenario)
        self.reset_state()

    def reset_state(self):
        """ Estado inicial do jogador: chamado na criação e no início de cada
            cenário e de cada run (veja set_active_scenario) """
        # gerador aleatório próprio do agente: todas as escolhas aleatórias do
        # jogador (e da sua estratégia e modelo de previsão) usam self.random,
        # nunca o módulo random global. A semente vem do random global, que o
        # EcoSimpy semeia no início de cada run; os agentes são reiniciados na
        # thread principal, sempre na mesma ordem. Assim, com o EventSchedule
        # em execution "threads", o resultado não depende da ordem em que as
        # threads executam os agentes, e é o mesmo em série, em threads e em
        # processos paralelos (parallel_runs).
        self.random = random.Random(random.getrandbits(64))

        self.payoff = 0
        self.other_play = ""

        # decisão atual
        self.my_play = "NOT GOING"

        # memória das frequências passadas: valor inicial entre 0 e a capacidade do bar
        self.memory = [self.random.randint(0, self.space.bar_capacity)]

        # estratégia nova => preditores com histórico de previsões e fitness zerado
        self.strategy = self.strategy_class(self, self.memory_recall)
        self.selected_predictor = ""
        self.predictor_fitness = 0.0
        self.predictor_prediction = 0

    def step(self):
        """ agent step """
        self.select_game()

    def select_game(self):
        """ The agent select a play from a strategy

        1. avalia o resultado do step anterior (payoff) e atualiza o fitness
           dos preditores com a frequência observada;
        2. faz as novas previsões e escolhe a jogada;
        3. registra o preditor usado, seu fitness atual e sua previsão.
        """
        self.game_payoff()
        self.my_play = self.strategy.select_game()
        name, fitness, prediction = self.strategy.selected_predictor()
        self.selected_predictor = name
        self.predictor_fitness = fitness[-1]
        self.predictor_prediction = prediction[-1]

    def play(self):
        """ The agent plays a strategy - method my_play """
        return self.my_play

    def game_payoff(self):
        """ Get the game payoff """
        self.payoff = self.strategy.payoff(self.my_play)

    def get_frequency(self, frequency):
        """"Get the frequency in the bar """
        self.memory.append(frequency)
        self.strategy.get_frequency(frequency)




class RandomPlayer(Player):
    """ A player that makes random decisions """
    strategy_class = RandomPlay

    def __init__(self, simulation, scenario, agent_number, agent_def):
        super().__init__(simulation, scenario,  agent_number, agent_def)
        self.strategy_name = "RandomPlayer"

    def reset_state(self):
        super().reset_state()
        self.selected_predictor = "random"
        self.predictor_fitness = 0
        self.bar_capacity = self.space.bar_capacity
        self.comfort_limit = self.space.comfort_limit

    def select_game(self):
        """Random selection of the game"""
        self.selected_predictor = "random"
        self.predictor_fitness = 0
        self.predictor_prediction = self.random.randint(0, self.bar_capacity)
        
        if self.random.random() > .5:
            self.my_play = "GOING"
        else:
            self.my_play = "NOT GOING"



class LikeCrowdedPlayer(Player):
    """ A player that likes crowded bars """
    strategy_class = LikeCrowded

    def __init__(self, simulation, scenario,  agent_number, agent_def):
        super().__init__(simulation, scenario,  agent_number, agent_def)
        self.strategy_name = "LikeCrowded"


class LikeSixtyPercentPlayer(Player):
    """ A player that hopes the bar is not crowded """
    strategy_class = LikeSixtyPercent

    def __init__(self, simulation, scenario,  agent_number, agent_def):
        super().__init__(simulation, scenario,  agent_number, agent_def)
        self.strategy_name = "LikeSixtyPercent"



class MeanPlayer(Player):
    """ Agente baseado em média: prevê a frequência pela média da memória """
    strategy_class = MeanStrategy

    def __init__(self, simulation, scenario,  agent_number, agent_def):
        super().__init__(simulation, scenario,  agent_number, agent_def)
        self.strategy_name = "Mean"





class TrendPlayer(Player):
    """ Agente seguidor de tendência: prevê a frequência pela variação
        das duas últimas frequências e vai ao bar se a tendência não é de queda """
    strategy_class = TrendStrategy

    def __init__(self, simulation, scenario,  agent_number, agent_def):
        super().__init__(simulation, scenario,  agent_number, agent_def)
        self.strategy_name = "Trend"





class ContrarianPlayer(Player):
    """ Agente anti-manada: acredita na reversão da última frequência
        e vai ao bar se a previsão não ultrapassa o limite de conforto """
    strategy_class = ContrarianStrategy

    def __init__(self, simulation, scenario,  agent_number, agent_def):
        super().__init__(simulation, scenario,  agent_number, agent_def)
        self.strategy_name = "Contrarian"





class GrudgerPlayer(Player):
    """ Agente intolerante à superlotação: após 3 rodadas lotadas
        consecutivas, fica 3 rodadas sem ir ao bar """
    strategy_class = GrudgerStrategy

    def __init__(self, simulation, scenario,  agent_number, agent_def):
        super().__init__(simulation, scenario,  agent_number, agent_def)
        self.strategy_name = "Grudger"




class FOMOPlayer(Player):
    """ Fear Of Missing Out: se não foi e o bar estava confortável,
        vai por impulso na rodada seguinte """
    strategy_class = FOMOStrategy

    def __init__(self, simulation, scenario,  agent_number, agent_def):
        super().__init__(simulation, scenario,  agent_number, agent_def)
        self.strategy_name = "FOMO"




class ReactivePlayer(Player):
    """ Win-Stay Lose-Shift: repete a jogada se ganhou, troca se perdeu """
    strategy_class = ReactiveStrategy

    def __init__(self, simulation, scenario,  agent_number, agent_def):
        super().__init__(simulation, scenario,  agent_number, agent_def)
        self.strategy_name = "Reactive"
