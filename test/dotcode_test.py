# Copyright (c) 2009, Willow Garage, Inc.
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
#    * Neither the name of the copyright holder nor the names of its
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

import unittest

from rqt_graph.dotcode import RosGraphDotcodeGenerator

PKG = 'rqt_graph'


class MockRclpyNode:
    pass


class DotcodeTest(unittest.TestCase):

    def test_split_filter_empty(self):
        gen = RosGraphDotcodeGenerator(MockRclpyNode())
        inc, exc = gen._split_filter_string('')
        self.assertEqual(['.*'], inc)
        self.assertEqual(0, len(exc))
        inc, exc = gen._split_filter_string('/')
        self.assertEqual(['.*'], inc)
        self.assertEqual(0, len(exc))

    def test_split_filter_includes(self):
        gen = RosGraphDotcodeGenerator(MockRclpyNode())
        inc, exc = gen._split_filter_string('foo')
        self.assertEqual(['foo'], inc)
        self.assertEqual(0, len(exc))
        inc, exc = gen._split_filter_string('foo,bar')
        self.assertEqual(['foo', 'bar'], inc)
        self.assertEqual(0, len(exc))

    def test_split_filter_excludes(self):
        gen = RosGraphDotcodeGenerator(MockRclpyNode())
        inc, exc = gen._split_filter_string('-foo')
        self.assertEqual(['.*'], inc)
        self.assertEqual(['foo'], exc)
        inc, exc = gen._split_filter_string('-foo,-bar')
        self.assertEqual(['.*'], inc)
        self.assertEqual(['foo', 'bar'], exc)

    def test_split_filter_both(self):
        gen = RosGraphDotcodeGenerator(MockRclpyNode())
        inc, exc = gen._split_filter_string('-foo , bar ,baz, -bam')
        self.assertEqual(['bar', 'baz'], inc)
        self.assertEqual(['foo', 'bam'], exc)

    class MockEdge():

        def __init__(self, start, end):
            self.start = start
            self.end = end

    def test_get_node_edge_map(self):
        gen = RosGraphDotcodeGenerator(MockRclpyNode())
        e1 = self.MockEdge('foo', 'bar')
        nmap = gen._get_node_edge_map([e1])
        self.assertEqual(2, len(nmap))
        self.assertTrue('foo' in nmap)
        self.assertTrue('bar' in nmap)
        self.assertEqual([], nmap['foo'].incoming)
        self.assertEqual([e1], nmap['foo'].outgoing)
        self.assertEqual([e1], nmap['bar'].incoming)
        self.assertEqual([], nmap['bar'].outgoing)

    def test_get_node_edge_map2(self):
        gen = RosGraphDotcodeGenerator(MockRclpyNode())
        e1 = self.MockEdge('foo', 'bar')
        e2 = self.MockEdge('bar', 'foo')
        e3 = self.MockEdge('foo', 'pam')
        nmap = gen._get_node_edge_map([e1, e2, e3])
        self.assertEqual(3, len(nmap))
        self.assertTrue('foo' in nmap)
        self.assertTrue('bar' in nmap)
        self.assertTrue('pam' in nmap)
        self.assertEqual([e2], nmap['foo'].incoming)
        self.assertEqual([e1, e3], nmap['foo'].outgoing)
        self.assertEqual([e1], nmap['bar'].incoming)
        self.assertEqual([e2], nmap['bar'].outgoing)

    def test_filter_leaf_topics_single_connection(self):
        gen = RosGraphDotcodeGenerator(MockRclpyNode())
        topic_nodes = ['foo', 'bar', 'pam', 'boo']
        e1 = self.MockEdge('n1', 'foo')
        e2 = self.MockEdge('n2', 'foo')
        e3 = self.MockEdge('n3', 'bar')
        e4 = self.MockEdge('bar', 'n4')
        e5 = self.MockEdge('n5', 'pam')
        e6 = self.MockEdge('boo', 'n6')
        edges = [e1, e2, e3, e4, e5, e6]
        node_connections = gen._get_node_edge_map(edges)
        print(node_connections)
        hide_single_connection_topics = True
        hide_dead_end_topics = False
        rnodes, redges = gen._filter_leaf_topics(topic_nodes,
                                                 edges,
                                                 node_connections,
                                                 hide_single_connection_topics,
                                                 hide_dead_end_topics
                                                 )
        self.assertEqual(['foo', 'bar'], rnodes)
        self.assertEqual([e1, e2, e3, e4], redges)
        self.assertEqual(['foo', 'bar', 'pam', 'boo'], topic_nodes)
        self.assertEqual([e1, e2, e3, e4, e5, e6], edges)

    def test_filter_leaf_topics_dead_end(self):
        gen = RosGraphDotcodeGenerator(MockRclpyNode())
        topic_nodes = ['foo', 'bar', 'pam', 'boo']
        e1 = self.MockEdge('n1', 'foo')
        e2 = self.MockEdge('n2', 'foo')
        e3 = self.MockEdge('n3', 'bar')
        e4 = self.MockEdge('bar', 'n4')
        e5 = self.MockEdge('n5', 'pam')
        e6 = self.MockEdge('boo', 'n6')
        edges = [e1, e2, e3, e4, e5, e6]
        node_connections = gen._get_node_edge_map(edges)
        print(node_connections)
        hide_single_connection_topics = False
        hide_dead_end_topics = True
        rnodes, redges = gen._filter_leaf_topics(topic_nodes,
                                                 edges,
                                                 node_connections,
                                                 hide_single_connection_topics,
                                                 hide_dead_end_topics
                                                 )
        self.assertEqual(['bar', 'boo'], rnodes)
        self.assertEqual([e3, e4, e6], redges)
        self.assertEqual(['foo', 'bar', 'pam', 'boo'], topic_nodes)
        self.assertEqual([e1, e2, e3, e4, e5, e6], edges)

    def test_filter_leaf_topics_both(self):
        gen = RosGraphDotcodeGenerator(MockRclpyNode())
        topic_nodes = ['foo', 'bar', 'pam', 'boo']
        e1 = self.MockEdge('n1', 'foo')
        e2 = self.MockEdge('n2', 'foo')
        e3 = self.MockEdge('n3', 'bar')
        e4 = self.MockEdge('bar', 'n4')
        e5 = self.MockEdge('n5', 'pam')
        e6 = self.MockEdge('boo', 'n6')
        edges = [e1, e2, e3, e4, e5, e6]
        node_connections = gen._get_node_edge_map(edges)
        print(node_connections)
        hide_single_connection_topics = True
        hide_dead_end_topics = True
        rnodes, redges = gen._filter_leaf_topics(topic_nodes,
                                                 edges,
                                                 node_connections,
                                                 hide_single_connection_topics,
                                                 hide_dead_end_topics
                                                 )
        self.assertEqual(['bar'], rnodes)
        self.assertEqual([e3, e4], redges)
        self.assertEqual(['foo', 'bar', 'pam', 'boo'], topic_nodes)
        self.assertEqual([e1, e2, e3, e4, e5, e6], edges)

    def test_accumulate_action_topics(self):
        gen = RosGraphDotcodeGenerator(MockRclpyNode())
        topic_nodes = ['foo/_action/feedback', 'foo/_action/status', 'bar']
        e1 = self.MockEdge('n1', 'foo/_action/feedback')
        e2 = self.MockEdge('n1', 'foo/_action/status')
        e3 = self.MockEdge('n2', 'bar')
        edges = [e1, e2, e3]
        node_connections = gen._get_node_edge_map(edges)
        rnodes, redges, raction_nodes = gen._accumulate_action_topics(
            topic_nodes, edges, node_connections)
        self.assertEqual(['bar'], rnodes)
        self.assertEqual([e3], redges)
        self.assertEqual(['foo'], list(raction_nodes.keys()))
        self.assertEqual([e1, e2], raction_nodes['foo']['incoming'])
        # The inputs are not changed
        self.assertEqual(['foo/_action/feedback', 'foo/_action/status', 'bar'], topic_nodes)
        self.assertEqual([e1, e2, e3], edges)

    def test_accumulate_action_topics_incomplete(self):
        gen = RosGraphDotcodeGenerator(MockRclpyNode())
        topic_nodes = ['foo/_action/feedback', 'bar']
        edges = [self.MockEdge('n1', 'foo/_action/feedback')]
        node_connections = gen._get_node_edge_map(edges)
        rnodes, redges, raction_nodes = gen._accumulate_action_topics(
            topic_nodes, edges, node_connections)
        self.assertEqual(topic_nodes, rnodes)
        self.assertEqual({}, raction_nodes)

    def test_filter_groups_connections(self):
        gen = RosGraphDotcodeGenerator(MockRclpyNode())
        to_kept = self.MockEdge('kept', ' /camera/image')
        to_filtered = self.MockEdge('filtered', ' /camera/image')
        from_kept = self.MockEdge(' /camera/image', 'kept')
        groups = {
            '/camera/image': {'topics': [], 'outgoing': [from_kept],
                              'incoming': [to_kept, to_filtered]},
            '/other': {'topics': [], 'outgoing': [], 'incoming': [to_filtered]},
        }
        filtered = gen._filter_groups_connections(groups, ['kept'])
        self.assertEqual(['/camera/image'], list(filtered.keys()))
        self.assertEqual([from_kept], filtered['/camera/image']['outgoing'])
        self.assertEqual([to_kept], filtered['/camera/image']['incoming'])
        # The input is not changed
        self.assertEqual([to_kept, to_filtered], groups['/camera/image']['incoming'])
