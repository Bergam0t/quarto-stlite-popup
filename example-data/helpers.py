"""A module for the example deck's app to import."""

import simpy


def queue_length(minutes, arrival_every=4, service_time=5):
    """Patients still waiting after `minutes`, with one nurse."""
    env = simpy.Environment()
    nurse = simpy.Resource(env, capacity=1)
    waiting = []

    def patient():
        with nurse.request() as request:
            waiting.append(request)
            yield request
            waiting.remove(request)
            yield env.timeout(service_time)

    def arrivals():
        while True:
            env.process(patient())
            yield env.timeout(arrival_every)

    env.process(arrivals())
    env.run(until=minutes)
    return len(waiting)
