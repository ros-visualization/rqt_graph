# Copyright (c) 2008, Open Source Robotics Foundation, Inc.
#
# Redistribution and use in source and binary forms, with or without
# modification, are permitted provided that the following conditions are met:
#
#    * Redistributions of source code must retain the above copyright
#      notice, this list of conditions and the following disclaimer.
#
#    * Redistributions in binary form must reproduce the above copyright
#      notice, this list of conditions and the following disclaimer in the
#      documentation and/or other materials provided with the distribution.
#
#    * Neither the name of the Willow Garage nor the names of its
#      contributors may be used to endorse or promote products derived from
#      this software without specific prior written permission.
#
# THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
# AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
# IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE
# ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE
# LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR
# CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF
# SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS
# INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN
# CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE)
# ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE
# POSSIBILITY OF SUCH DAMAGE.

# Revision $Id$
# Adopted from the ROS1 ros_comm repository
# https://github.com/ros/ros_comm/blob/5de058ad1bbf3a525ae3f5288a76e59ec0dd62d0/tools/rosgraph/src/rosgraph/impl/graph.py

"""Data structures and library for representing ROS Computation Graph state."""

from collections import defaultdict
import itertools

from python_qt_binding.QtCore import qDebug, qWarning
from rclpy.qos import qos_check_compatible
from rclpy.qos import QoSCompatibility


def topic_node(topic):
    """
    Prepend space to avoid topic/node name aliasing.

    In order to prevent topic/node name aliasing, we have to remap
    topic node names. Currently we just prepend a space, which is
    an illegal ROS name and thus not aliased.
    @return str: topic mapped to a graph node name.
    """
    return ' ' + topic


def node_topic(node):
    """
    Undo topic_node() mangling.

    Inverse of topic_node
    @return str: undo topic_node() operation
    """
    return node[1:]


class EdgeList(object):
    """Data structure for storing Edge instances."""

    __slots__ = ['edges_by_start', 'edges_by_end']

    def __init__(self):
        # in order to make it easy to purge edges, we double-index them
        self.edges_by_start = {}
        self.edges_by_end = {}

    def __iter__(self):
        return itertools.chain(*list(self.edges_by_start.values()))

    def has(self, edge):
        return edge in self

    def __contains__(self, edge):
        """
        Determine whether an edge is in the edge list.

        @return: True if edge is in edge list
        @rtype: bool
        """
        key = edge.key
        return key in self.edges_by_start and edge in self.edges_by_start[key]

    def add(self, edge):
        """
        Add an edge to our internal representation.

        @param edge: edge to add
        @type  edge: Edge
        """
        # see note in __init__
        def update_map(edge_map, key, edge):
            if key in edge_map:
                edges = edge_map[key]
                if edge not in edges:
                    edges.append(edge)
                    return True
                else:
                    return False
            else:
                edge_map[key] = [edge]
                return True

        updated = update_map(self.edges_by_start, edge.key, edge)
        updated = update_map(self.edges_by_end, edge.rkey, edge) or updated
        return updated

    def add_edges(self, start, dest, direction, label='', qos=None):
        """
        Create Edge instances for args and add resulting edges to edge list.

        A convenience method to avoid repetitve logging, etc.
        @param edge_list: data structure to add edge to
        @type  edge_list: EdgeList
        @param start: name of start node. If None, warning will be logged and add fails
        @type  start: str
        @param dest: name of start node. If None, warning will be logged and add fails
        @type  dest: str
        @param direction: direction string (i/o/b)
        @type  direction: str
        @return: True if update occurred
        @rtype: bool
        """
        # the warnings should generally be temporary, occurring if the
        # graph information becomes stale while we are still
        # doing an update
        updated = False
        if not start:
            qWarning(f'cannot add edge: cannot map start [{start}] to a node name')
        elif not dest:
            qWarning(f'cannot add edge: cannot map dest [{dest}] to a node name')
        else:
            for args in edge_args(start, dest, direction, label, qos):
                updated = self.add(Edge(*args)) or updated
        return updated

    def delete_all(self, node):
        """
        Delete all edges that start or end at node.

        @param node: name of node
        @type  node: str
        """
        def matching(which_map, pref):
            return [which_map[k] for k in which_map.keys() if k.startswith(pref)]

        pref = node + '|'
        edge_lists = matching(self.edges_by_start, pref) + matching(self.edges_by_end, pref)
        for el in edge_lists:
            for e in el:
                self.delete(e)

    def delete(self, edge):
        # see note in __init__
        def update_map(which_map, key, edge):
            if key in which_map:
                edges = which_map[key]
                if edge in edges:
                    edges.remove(edge)
                    return True
        update_map(self.edges_by_start, edge.key, edge)
        update_map(self.edges_by_end, edge.rkey, edge)


class Edge(object):
    """Data structure for representing ROS node graph edge."""

    __slots__ = ['start', 'end', 'label', 'key', 'rkey', 'qos']

    def __init__(self, start, end, label='', qos=None):
        self.start = start
        self.end = end
        self.label = label
        self.qos = qos
        self.key = f'{self.start}|{self.label}'
        # reverse key, indexed from end
        self.rkey = f'{self.end}|{self.label}'

    def __ne__(self, other):
        return self.start != other.start or self.end != other.end

    def __str__(self):
        return f'{self.start}->{self.end}'

    def __eq__(self, other):
        return self.start == other.start and self.end == other.end and \
            self.label == other.label and self.qos == other.qos


def edge_args(start, dest, direction, label, qos):
    """
    Compute argument ordering for Edge constructor based on direction flag.

    @param direction str: 'i', 'o', or 'b' (in/out/bidir) relative to start
    @param start str: name of starting node
    @param start dest: name of destination node
    """
    edge_args = []
    if direction in ['o', 'b']:
        edge_args.append((start, dest, label, qos))
    if direction in ['i', 'b']:
        edge_args.append((dest, start, label, qos))
    return edge_args


class Graph(object):
    """Utility class for reading the state of the running ROS graph."""

    def __init__(self, node, node_ns='/', topic_ns='/'):
        self._node = node
        self.node_ns = node_ns or '/'
        self.topic_ns = topic_ns or '/'

        # ROS nodes
        self.nn_nodes = set()
        # ROS topic nodes
        self.nt_nodes = set()

        # ROS services
        self.srvs = set()
        # ROS node->node transport connections
        self.nn_edges = EdgeList()
        # ROS node->topic connections
        self.nt_edges = EdgeList()

        # dictionary with qos incompatibilities found
        # {topic_name: {publisher_node_name: [subscription_node_name, ...], ...}, ...}
        self.topic_with_qos_incompatibility = defaultdict(lambda: defaultdict(list))

        # same type as topic_with_qos_incompatibility
        self.topic_with_type_incompatibility = defaultdict(lambda: defaultdict(list))

        # names and types of the publishers, subscriptions and services of each node
        # {node_name: [(name, [type1, ...]), ...], ...}
        self.node_publishers = {}
        self.node_subscriptions = {}
        self.node_services = {}
        # {topic_name: [type1, ...], ...}
        self.topic_types = {}

    def _graph_refresh(self):
        """
        Refresh the graph.

        @return: True if nodes information was updated
        @rtype: bool
        """
        updated = False
        publishers = defaultdict(list)
        subscriptions = defaultdict(list)
        servers = defaultdict(list)

        publisher_topic_names = set()
        subscriber_topic_names = set()

        # {topic_name: {node_name: [type1, ...]}}
        publisher_topic_types = defaultdict(lambda: defaultdict(list))
        subscriber_topic_types = defaultdict(lambda: defaultdict(list))

        node_publishers = {}
        node_subscriptions = {}
        node_services = {}
        topic_types = defaultdict(set)

        for name, namespace in self._node.get_node_names_and_namespaces():
            node_name = namespace + name if namespace.endswith('/') else namespace + '/' + name

            node_publishers[node_name] = \
                self._node.get_publisher_names_and_types_by_node(name, namespace)
            for topic_name, publisher_type in node_publishers[node_name]:
                publishers[topic_name].append(node_name)
                publisher_topic_types[topic_name][node_name].append(publisher_type)
                publisher_topic_names.add(topic_name)
                topic_types[topic_name].update(publisher_type)

            node_subscriptions[node_name] = \
                self._node.get_subscriber_names_and_types_by_node(name, namespace)
            for topic_name, subscriber_type in node_subscriptions[node_name]:
                subscriptions[topic_name].append(node_name)
                subscriber_topic_types[topic_name][node_name].append(subscriber_type)
                subscriber_topic_names.add(topic_name)
                topic_types[topic_name].update(subscriber_type)

            node_services[node_name] = \
                self._node.get_service_names_and_types_by_node(name, namespace)
            for service_name, service_type in node_services[node_name]:
                servers[service_name].append(node_name)

        self.node_publishers = node_publishers
        self.node_subscriptions = node_subscriptions
        self.node_services = node_services
        self.topic_types = {topic: sorted(types) for topic, types in topic_types.items()}

        publisher_qos_lists = defaultdict(lambda: defaultdict(list))
        for topic_name in publisher_topic_names:
            for topic_endpoint_info in self._node.get_publishers_info_by_topic(topic_name):
                node_name = topic_endpoint_info.node_namespace
                if not node_name.endswith('/'):
                    node_name += '/'
                node_name += topic_endpoint_info.node_name
                publisher_qos_lists[topic_name][node_name].append(topic_endpoint_info.qos_profile)
        subscriber_qos_lists = defaultdict(lambda: defaultdict(list))
        for topic_name in subscriber_topic_names:
            for topic_endpoint_info in self._node.get_subscriptions_info_by_topic(topic_name):
                node_name = topic_endpoint_info.node_namespace
                if not node_name.endswith('/'):
                    node_name += '/'
                node_name += topic_endpoint_info.node_name
                subscriber_qos_lists[topic_name][node_name].append(topic_endpoint_info.qos_profile)

        for topic, node_qos_profiles_dict in publisher_qos_lists.items():
            for pub_node, pub_qos_list in node_qos_profiles_dict.items():
                for sub_node, sub_qos_list in subscriber_qos_lists[topic].items():
                    if any(
                        qos_check_compatible(pub_qos, sub_qos)[0] == QoSCompatibility.ERROR
                        for pub_qos in pub_qos_list
                        for sub_qos in sub_qos_list
                    ):
                        self.topic_with_qos_incompatibility[topic][pub_node].append(sub_node)

        for topic_name, topic_subscribers in subscriber_topic_types.items():
            for subscriber, subscriber_types in topic_subscribers.items():
                for subscriber_type in subscriber_types:
                    for publisher, publisher_types in publisher_topic_types[
                        topic_name
                    ].items():
                        if subscriber_type not in publisher_types:
                            self.topic_with_type_incompatibility[topic_name][
                                publisher
                            ].append(subscriber)

        pubs = list(publishers.items())
        subs = list(subscriptions.items())
        srvs = list(servers.items())

        nodes = []
        nt_edges = EdgeList()
        nt_nodes = self.nt_nodes
        for state, direction in ((pubs, 'o'), (subs, 'i')):
            for topic, l in state:
                if topic.startswith(self.topic_ns):
                    nodes.extend([n for n in l if n.startswith(self.node_ns)])
                    nt_nodes.add(topic_node(topic))
                    for node in l:
                        if direction == 'o':
                            qos_list = publisher_qos_lists[topic][node]
                        elif direction == 'i':
                            qos_list = subscriber_qos_lists[topic][node]
                        else:
                            qos_list = {None}
                        for qos in qos_list:
                            updated |= nt_edges.add_edges(
                                node, topic_node(topic), direction, qos=qos)
        self.nt_nodes = nt_nodes
        self.nt_edges = nt_edges

        nn_edges = EdgeList()
        for topic, pub_nodes in publishers.items():
            for pub_node, sub_node in itertools.product(pub_nodes, subscriptions.get(topic, [])):
                updated = nn_edges.add_edges(pub_node, sub_node, 'o', topic) or updated
        self.nn_edges = nn_edges

        nodes = set(nodes)

        srvs = {s for s, _ in srvs}
        purge = None
        if nodes ^ self.nn_nodes:
            purge = self.nn_nodes - nodes
            self.nn_nodes = nodes
            updated = True
        if srvs ^ self.srvs:
            self.srvs = srvs
            updated = True

        if purge:
            qDebug(f"following nodes and related edges will be purged: {','.join(purge)}")
            for p in purge:
                self.nn_edges.delete_all(p)
                self.nt_edges.delete_all(p)

        qDebug(f'Graph refresh: done, updated[{updated}]')
        return updated

    def update(self):
        """
        Update the graph from the ROS 2 discovery.

        @return: True if the graph changed
        @rtype: bool
        """
        return self._graph_refresh()
